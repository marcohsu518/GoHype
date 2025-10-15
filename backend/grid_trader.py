import threading
import time
from datetime import datetime
from typing import Dict, List, Optional
from math import log10, floor

class GridTrader:
    # Hyperliquid minimum order value requirement
    MIN_ORDER_VALUE_USD = 10.0
    
    def __init__(self, client, symbol, lower_price, upper_price, grid_levels, total_investment, is_spot=True):
        self.client = client
        self.symbol = symbol
        self.lower_price = lower_price
        self.upper_price = upper_price
        self.grid_levels = grid_levels
        self.total_investment = total_investment
        self.is_spot = is_spot
        
        self.is_running = False
        self.thread = None
        
        # Grid configuration
        self.grid_prices = []
        self.order_size = 0
        
        # Inventory tracking for spot trading
        self.base_inventory = 0.0  # Amount of base token held
        self.usdc_balance = 0.0    # USDC available
        
        # Order tracking with enhanced state
        self.active_orders = {}      # oid -> order_data
        self.grid_level_state = {}   # price -> {'status': 'empty'|'buy_pending'|'holding'|'sell_pending', 'oid': ..., 'size': ...}
        self.filled_orders = []
        self.total_profit = 0.0
        
        # For spot trading, we need the full pair format (e.g., "HYPE/USDC")
        if self.is_spot and '/' not in self.symbol:
            self.trading_symbol = f"{self.symbol}/USDC"
        else:
            self.trading_symbol = self.symbol
        
        # Get asset-specific size precision from Hyperliquid
        self.size_decimals = self.client.get_asset_size_decimals(self.symbol)
        print(f"Order size precision for {self.symbol}: {self.size_decimals} decimal places")
        
        self._calculate_grid_prices()
        self._init_grid_state()
    
    def _round_to_sig_figs(self, value, sig_figs=5):
        """Round to specified significant figures for Hyperliquid API compliance"""
        if value == 0:
            return 0
        return round(value, -int(floor(log10(abs(value)))) + (sig_figs - 1))
    
    def _calculate_grid_prices(self):
        price_step = (self.upper_price - self.lower_price) / (self.grid_levels - 1)
        # Round each grid price to 5 significant figures for API compliance
        self.grid_prices = [
            self._round_to_sig_figs(self.lower_price + i * price_step) 
            for i in range(self.grid_levels)
        ]
        
        # Calculate order size ensuring it meets Hyperliquid's minimum $10 USD requirement
        initial_order_size = self.total_investment / (self.grid_levels - 1)
        self.order_size = max(initial_order_size, self.MIN_ORDER_VALUE_USD)
        
        if self.order_size > initial_order_size:
            print(f"⚠️  Order size adjusted from ${initial_order_size:.2f} to ${self.order_size:.2f} to meet Hyperliquid's ${self.MIN_ORDER_VALUE_USD} minimum")
            print(f"⚠️  Note: Fewer orders will be placed based on available capital")
    
    def _init_grid_state(self):
        """Initialize grid level states"""
        for price in self.grid_prices:
            self.grid_level_state[price] = {
                'status': 'empty',
                'oid': None,
                'size': 0,
                'paired_price': None
            }
    
    def _refresh_balances(self):
        """Refresh wallet balances from Hyperliquid"""
        try:
            balance_data = self.client.get_spot_balance()
            if balance_data and 'balances' in balance_data:
                for bal in balance_data['balances']:
                    if bal['coin'] == 'USDC':
                        self.usdc_balance = bal['available']
                    elif bal['coin'] == self.symbol:
                        self.base_inventory = bal['available']
                print(f"Balances refreshed: {self.symbol}={self.base_inventory}, USDC={self.usdc_balance}")
        except Exception as e:
            print(f"Error refreshing balances: {e}")
    
    def start(self):
        if self.is_running:
            return
        
        self.is_running = True
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()
    
    def stop(self):
        self.is_running = False
        if self.thread:
            self.thread.join(timeout=5)
        
        # Cancel all existing grid orders first
        print("Canceling all grid orders...")
        self.client.cancel_all_orders(self.trading_symbol)
        self.active_orders = {}
        self._init_grid_state()
        
        # FIX ISSUE 2: Close all open positions after canceling grid orders
        # This prevents the race condition where we cancel the sell order before it fills
        self._refresh_balances()
        if self.base_inventory > 0:
            try:
                print(f"Closing position: Selling {self.base_inventory} {self.symbol} at market...")
                # Get current market price
                current_price = self.client.get_current_price(self.symbol)
                # Round inventory to asset precision
                sell_size = round(self.base_inventory, self.size_decimals)
                
                # Place aggressive limit sell order (sell well below market for quick fill)
                # Using 0.5% below market to ensure execution
                sell_price = self._round_to_sig_figs(current_price * 0.995, 5)
                
                result = self.client.place_order(
                    symbol=self.trading_symbol,
                    is_buy=False,
                    size=sell_size,
                    price=sell_price
                )
                
                # Check if order was placed successfully
                if result and 'response' in result:
                    response_data = result['response'].get('data', {})
                    if 'statuses' in response_data and response_data['statuses']:
                        status = response_data['statuses'][0]
                        if 'resting' in status:
                            print(f"✓ Liquidation order placed: Selling {sell_size} {self.symbol} at ${sell_price}")
                            print(f"⚠️  Note: Please verify position closed on exchange. Order may still be filling.")
                        elif 'filled' in status:
                            print(f"✓ Position closed immediately: Sold {sell_size} {self.symbol}")
                        else:
                            print(f"⚠️  Warning: Liquidation order status unknown. Please check exchange.")
                    else:
                        print(f"⚠️  Warning: Could not verify liquidation order. Please close position manually on exchange.")
                else:
                    print(f"⚠️  Warning: Could not place liquidation order. Please close {self.base_inventory} {self.symbol} manually on exchange.")
            except Exception as e:
                print(f"Error closing position: {e}")
                print(f"⚠️  WARNING: You still hold {self.base_inventory} {self.symbol}. Please close manually on exchange!")
        
        print("Grid trading stopped.")
    
    def _run_loop(self):
        self._place_initial_orders()
        
        reconcile_counter = 0
        while self.is_running:
            try:
                self._check_and_update_orders()
                
                # Reconcile state every 30 seconds (15 iterations at 2s each)
                reconcile_counter += 1
                if reconcile_counter >= 15:
                    self._reconcile_state()
                    reconcile_counter = 0
                
                time.sleep(2)
            except Exception as e:
                print(f"Error in grid trading loop: {e}")
                time.sleep(5)
    
    def _place_initial_orders(self):
        """
        SPOT TRADING LOGIC: Only place BUY orders below current price
        Cannot place sell orders without inventory!
        """
        try:
            # Refresh balances before placing orders
            self._refresh_balances()
            
            # Get current price
            current_price = self.client.get_current_price(self.symbol)
            print(f"Current price for {self.symbol}: {current_price}")
            print(f"Available USDC: {self.usdc_balance}")
            print(f"Placing initial BUY orders for {self.trading_symbol} (spot trading - no sells without inventory)")
            print(f"Grid levels: {self.grid_prices}")
            
            # ONLY place buy orders below current price
            for grid_price in self.grid_prices:
                if grid_price < current_price:
                    print(f"Placing buy order at {grid_price}")
                    self._place_buy_order(grid_price)
                else:
                    print(f"Skipping price {grid_price} (above market - will sell only after acquiring inventory)")
                    
        except Exception as e:
            print(f"Error placing initial orders: {e}")
            import traceback
            traceback.print_exc()
    
    def _place_buy_order(self, price, size=None):
        """Place a buy order at the specified price"""
        # Check if we already have an order at this level
        if self.grid_level_state[price]['status'] in ['buy_pending', 'holding', 'sell_pending']:
            return
            
        try:
            # Round price to 5 significant figures for API compliance
            rounded_price = self._round_to_sig_figs(price, 5)
            
            # Calculate size if not provided
            if size is None:
                # Use asset-specific size decimals for correct precision
                size = round(self.order_size / rounded_price, self.size_decimals)
            
            # Check if we have enough USDC
            cost = size * rounded_price
            if cost > self.usdc_balance:
                print(f"Insufficient USDC for buy order at {rounded_price}: need {cost}, have {self.usdc_balance}")
                return
            
            print(f"Placing buy order: {size} {self.symbol} @ {rounded_price} USDC (cost: {cost} USDC)")
            
            # Place order via API
            result = self.client.place_order(
                symbol=self.trading_symbol,
                is_buy=True,
                size=size,
                price=rounded_price
            )
            
            # Validate API response
            if not result or 'response' not in result:
                print(f"ERROR: Invalid API response for buy order at {rounded_price}: {result}")
                return
            
            response_data = result['response'].get('data', {})
            if 'statuses' not in response_data or not response_data['statuses']:
                print(f"ERROR: No status in API response for buy order at {rounded_price}: {result}")
                return
            
            status = response_data['statuses'][0]
            
            # Check if order was rejected
            if 'error' in status:
                print(f"ERROR: Order rejected at {rounded_price}: {status['error']}")
                return
            
            # Extract order ID
            if 'resting' in status:
                oid = status['resting']['oid']
                print(f"✓ Buy order placed successfully: OID={oid}, Price={rounded_price}, Size={size}")
                
                # Update state
                order_data = {
                    'oid': oid,
                    'type': 'buy',
                    'price': price,
                    'size': size,
                    'grid_level': price
                }
                self.active_orders[oid] = order_data
                self.grid_level_state[price] = {
                    'status': 'buy_pending',
                    'oid': oid,
                    'size': size,
                    'paired_price': None
                }
                
                # Reduce available USDC
                self.usdc_balance -= cost
            else:
                print(f"WARNING: Unexpected order status at {rounded_price}: {status}")
                
        except Exception as e:
            print(f"Error placing buy order at {price}: {e}")
            import traceback
            traceback.print_exc()
    
    def _place_sell_order(self, price, size):
        """Place a sell order at the specified price with given size (from inventory)"""
        # Check if we already have an order at this level
        if self.grid_level_state[price]['status'] in ['buy_pending', 'sell_pending']:
            return
            
        try:
            # Round price to 5 significant figures for API compliance
            rounded_price = self._round_to_sig_figs(price, 5)
            
            # Round size to asset-specific precision
            rounded_size = round(size, self.size_decimals)
            
            # Check if we have enough inventory
            if rounded_size > self.base_inventory:
                print(f"Insufficient {self.symbol} for sell order at {rounded_price}: need {rounded_size}, have {self.base_inventory}")
                return
            
            print(f"Placing sell order: {rounded_size} {self.symbol} @ {rounded_price} USDC (from inventory)")
            
            # Place order via API
            result = self.client.place_order(
                symbol=self.trading_symbol,
                is_buy=False,
                size=rounded_size,
                price=rounded_price
            )
            
            # Validate API response
            if not result or 'response' not in result:
                print(f"ERROR: Invalid API response for sell order at {rounded_price}: {result}")
                return
            
            response_data = result['response'].get('data', {})
            if 'statuses' not in response_data or not response_data['statuses']:
                print(f"ERROR: No status in API response for sell order at {rounded_price}: {result}")
                return
            
            status = response_data['statuses'][0]
            
            # Check if order was rejected
            if 'error' in status:
                print(f"ERROR: Sell order rejected at {rounded_price}: {status['error']}")
                return
            
            # Extract order ID
            if 'resting' in status:
                oid = status['resting']['oid']
                print(f"✓ Sell order placed successfully: OID={oid}, Price={rounded_price}, Size={rounded_size}")
                
                # Update state
                order_data = {
                    'oid': oid,
                    'type': 'sell',
                    'price': price,
                    'size': rounded_size,
                    'grid_level': price
                }
                self.active_orders[oid] = order_data
                self.grid_level_state[price] = {
                    'status': 'sell_pending',
                    'oid': oid,
                    'size': rounded_size,
                    'paired_price': None
                }
                
                # Reduce available inventory
                self.base_inventory -= rounded_size
            else:
                print(f"WARNING: Unexpected sell order status at {rounded_price}: {status}")
                
        except Exception as e:
            print(f"Error placing sell order at {price}: {e}")
            import traceback
            traceback.print_exc()
    
    def _check_and_update_orders(self):
        """Check for filled orders and place paired orders"""
        try:
            # Get open orders from exchange
            open_orders = self.client.get_open_orders()
            open_oids = {order['oid'] for order in open_orders}
            
            # Find filled orders (in our tracking but not on exchange)
            filled_oids = set(self.active_orders.keys()) - open_oids
            
            if filled_oids:
                # Refresh balances after fills
                self._refresh_balances()
            
            for oid in filled_oids:
                order_info = self.active_orders[oid]
                self._handle_filled_order(order_info)
                del self.active_orders[oid]
                
        except Exception as e:
            print(f"Error checking orders: {e}")
    
    def _handle_filled_order(self, order_info):
        """
        Handle filled order with SPOT TRADING LOGIC:
        - Buy filled → Place sell one level above (with the inventory just acquired)
        - Sell filled → Place buy one level below (to re-accumulate)
        """
        try:
            print(f"✓ Order filled: {order_info['type'].upper()} @ {order_info['price']}, Size={order_info['size']}")
            
            self.filled_orders.append({
                **order_info,
                'filled_at': datetime.now().isoformat()
            })
            
            grid_price = order_info['grid_level']
            grid_index = self.grid_prices.index(grid_price)
            
            if order_info['type'] == 'buy':
                # Buy filled - we now have inventory
                # Update state to 'holding'
                self.grid_level_state[grid_price]['status'] = 'holding'
                
                # Place sell order ONE level above with the size we just bought
                if grid_index < len(self.grid_prices) - 1:
                    next_price = self.grid_prices[grid_index + 1]
                    print(f"Buy filled at {grid_price} → Placing sell at {next_price} with size {order_info['size']}")
                    self._place_sell_order(next_price, order_info['size'])
                    
                    # Calculate potential profit
                    profit = (next_price - grid_price) * order_info['size']
                    print(f"Potential profit when sell fills: ${profit:.2f}")
                else:
                    print(f"Buy filled at highest grid level - no sell to place")
                
            elif order_info['type'] == 'sell':
                # Sell filled - inventory sold, reset THIS level to empty
                self.grid_level_state[grid_price] = {
                    'status': 'empty',
                    'oid': None,
                    'size': 0,
                    'paired_price': None
                }
                
                # Place buy order ONE level below to re-accumulate
                if grid_index > 0:
                    prev_price = self.grid_prices[grid_index - 1]
                    
                    # CRITICAL FIX: Reset the lower grid level to empty BEFORE placing buy order
                    # This allows the buy order to be placed (guard check will pass)
                    self.grid_level_state[prev_price] = {
                        'status': 'empty',
                        'oid': None,
                        'size': 0,
                        'paired_price': None
                    }
                    
                    print(f"Sell filled at {grid_price} → Placing buy at {prev_price}")
                    self._place_buy_order(prev_price)
                    
                    # Calculate realized profit
                    profit = (grid_price - prev_price) * order_info['size']
                    self.total_profit += profit
                    print(f"✓ Profit realized: ${profit:.2f} (Total: ${self.total_profit:.2f})")
                else:
                    print(f"Sell filled at lowest grid level - no buy to place")
                    
        except Exception as e:
            print(f"Error handling filled order: {e}")
            import traceback
            traceback.print_exc()
    
    def get_config(self):
        return {
            'symbol': self.symbol,
            'lower_price': self.lower_price,
            'upper_price': self.upper_price,
            'grid_levels': self.grid_levels,
            'total_investment': self.total_investment,
            'grid_prices': self.grid_prices
        }
    
    def get_stats(self):
        return {
            'total_profit': round(self.total_profit, 2),
            'filled_orders_count': len(self.filled_orders),
            'active_orders_count': len(self.active_orders),
            'base_inventory': round(self.base_inventory, 4),
            'usdc_balance': round(self.usdc_balance, 2)
        }
    
    def get_active_orders(self):
        return list(self.active_orders.values())
    
    def _reconcile_state(self):
        """
        Reconcile internal state with actual exchange orders
        - Find orders on exchange that we don't know about
        - Find orders in our state that are no longer on exchange
        - Re-place buy orders at empty grid levels below current price
        """
        try:
            print("Running state reconciliation...")
            
            # Get actual orders from exchange
            exchange_orders = self.client.get_open_orders()
            exchange_oids = {order['oid']: order for order in exchange_orders}
            
            # Find missing orders (on exchange but not in our state)
            tracked_oids = set(self.active_orders.keys())
            missing_oids = set(exchange_oids.keys()) - tracked_oids
            
            if missing_oids:
                print(f"WARNING: Found {len(missing_oids)} untracked orders on exchange - canceling them")
                for oid in missing_oids:
                    try:
                        self.client.cancel_order(self.trading_symbol, oid)
                        print(f"Canceled untracked order: {oid}")
                    except Exception as e:
                        print(f"Error canceling untracked order {oid}: {e}")
            
            # Find ghost orders (in our state but not on exchange)
            ghost_oids = tracked_oids - set(exchange_oids.keys())
            
            if ghost_oids:
                print(f"WARNING: Found {len(ghost_oids)} ghost orders in state - cleaning up")
                for oid in ghost_oids:
                    order_info = self.active_orders[oid]
                    grid_price = order_info['grid_level']
                    
                    # Reset grid level state
                    self.grid_level_state[grid_price] = {
                        'status': 'empty',
                        'oid': None,
                        'size': 0,
                        'paired_price': None
                    }
                    
                    # Remove from active orders
                    del self.active_orders[oid]
                    print(f"Cleaned ghost order: {oid} at price {grid_price}")
            
            # Refresh balances for accuracy
            self._refresh_balances()
            
            # FIX ISSUE 1: Re-place buy orders at empty grid levels below current price
            # This handles the case where price moved up past grid levels and then came back down
            try:
                current_price = self.client.get_current_price(self.symbol)
                for grid_price in self.grid_prices:
                    grid_state = self.grid_level_state[grid_price]
                    
                    # If grid level is empty AND price is above this level AND we have USDC
                    if grid_state['status'] == 'empty' and grid_price < current_price and self.usdc_balance >= self.order_size:
                        print(f"Re-placing buy order at {grid_price} (price crossed above and returned)")
                        self._place_buy_order(grid_price)
            except Exception as e:
                print(f"Error re-placing buy orders: {e}")
            
            if not missing_oids and not ghost_oids:
                print("✓ State reconciliation complete - all in sync")
            
        except Exception as e:
            print(f"Error during state reconciliation: {e}")
            import traceback
            traceback.print_exc()
