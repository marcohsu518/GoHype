import threading
import time
from datetime import datetime
from typing import Dict, List, Optional

class GridTrader:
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
        
        self.grid_prices = []
        self.active_orders = {}
        self.grid_level_orders = {}
        self.filled_orders = []
        self.total_profit = 0.0
        
        # For spot trading, we need the full pair format (e.g., "HYPE/USDC")
        # If only base symbol is provided, append "/USDC"
        if self.is_spot and '/' not in self.symbol:
            self.trading_symbol = f"{self.symbol}/USDC"
        else:
            self.trading_symbol = self.symbol
        
        self._calculate_grid_prices()
    
    def _round_to_sig_figs(self, value, sig_figs=5):
        """Round to specified significant figures for Hyperliquid API compliance"""
        if value == 0:
            return 0
        from math import log10, floor
        return round(value, -int(floor(log10(abs(value)))) + (sig_figs - 1))
    
    def _calculate_grid_prices(self):
        price_step = (self.upper_price - self.lower_price) / (self.grid_levels - 1)
        # Round each grid price to 5 significant figures for API compliance
        self.grid_prices = [
            self._round_to_sig_figs(self.lower_price + i * price_step) 
            for i in range(self.grid_levels)
        ]
        self.order_size = self.total_investment / (self.grid_levels - 1)
    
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
        
        self.client.cancel_all_orders(self.trading_symbol)
        self.active_orders = {}
        self.grid_level_orders = {}
    
    def _run_loop(self):
        self._place_initial_orders()
        
        while self.is_running:
            try:
                self._check_and_update_orders()
                time.sleep(2)
            except Exception as e:
                print(f"Error in grid trading loop: {e}")
                time.sleep(5)
    
    def _place_initial_orders(self):
        try:
            # Use the base symbol for price lookup
            current_price = self.client.get_current_price(self.symbol)
            print(f"Current price for {self.symbol}: {current_price}")
            print(f"Placing initial orders for {self.trading_symbol}")
            print(f"Grid levels: {self.grid_prices}")
            
            for grid_price in self.grid_prices:
                if grid_price < current_price:
                    print(f"Placing buy order at {grid_price}")
                    self._place_buy_order(grid_price)
                elif grid_price > current_price:
                    print(f"Placing sell order at {grid_price}")
                    self._place_sell_order(grid_price)
        except Exception as e:
            print(f"Error placing initial orders: {e}")
            import traceback
            traceback.print_exc()
    
    def _has_order_at_level(self, grid_price: float) -> bool:
        return grid_price in self.grid_level_orders
    
    def _place_buy_order(self, price):
        if self._has_order_at_level(price):
            return
            
        try:
            # Round price to 5 significant figures for API compliance
            rounded_price = self._round_to_sig_figs(price, 5)
            size = round(self.order_size / rounded_price, 4)
            
            # Pass size and price as floats - SDK converts to strings internally
            result = self.client.place_order(
                symbol=self.trading_symbol,
                is_buy=True,
                size=size,
                price=rounded_price
            )
            
            if result and 'response' in result and 'data' in result['response']:
                if 'statuses' in result['response']['data']:
                    status = result['response']['data']['statuses'][0]
                    if 'resting' in status:
                        oid = status['resting']['oid']
                        order_data = {
                            'oid': oid,
                            'type': 'buy',
                            'price': price,
                            'size': size,
                            'grid_level': price
                        }
                        self.active_orders[oid] = order_data
                        self.grid_level_orders[price] = oid
        except Exception as e:
            print(f"Error placing buy order at {price}: {e}")
    
    def _place_sell_order(self, price):
        if self._has_order_at_level(price):
            return
            
        try:
            # Round price to 5 significant figures for API compliance
            rounded_price = self._round_to_sig_figs(price, 5)
            size = round(self.order_size / rounded_price, 4)
            
            # Pass size and price as floats - SDK converts to strings internally
            result = self.client.place_order(
                symbol=self.trading_symbol,
                is_buy=False,
                size=size,
                price=rounded_price
            )
            
            if result and 'response' in result and 'data' in result['response']:
                if 'statuses' in result['response']['data']:
                    status = result['response']['data']['statuses'][0]
                    if 'resting' in status:
                        oid = status['resting']['oid']
                        order_data = {
                            'oid': oid,
                            'type': 'sell',
                            'price': price,
                            'size': size,
                            'grid_level': price
                        }
                        self.active_orders[oid] = order_data
                        self.grid_level_orders[price] = oid
        except Exception as e:
            print(f"Error placing sell order at {price}: {e}")
    
    def _check_and_update_orders(self):
        try:
            open_orders = self.client.get_open_orders()
            open_oids = {order['oid'] for order in open_orders}
            
            filled_oids = set(self.active_orders.keys()) - open_oids
            
            for oid in filled_oids:
                order_info = self.active_orders[oid]
                self._handle_filled_order(order_info)
                del self.active_orders[oid]
                if order_info['grid_level'] in self.grid_level_orders:
                    del self.grid_level_orders[order_info['grid_level']]
        except Exception as e:
            print(f"Error checking orders: {e}")
    
    def _handle_filled_order(self, order_info):
        try:
            self.filled_orders.append({
                **order_info,
                'filled_at': datetime.now().isoformat()
            })
            
            grid_price = order_info['grid_level']
            grid_index = self.grid_prices.index(grid_price)
            
            if order_info['type'] == 'buy' and grid_index < len(self.grid_prices) - 1:
                next_price = self.grid_prices[grid_index + 1]
                self._place_sell_order(next_price)
                
                profit = (next_price - grid_price) * order_info['size']
                self.total_profit += profit
                
            elif order_info['type'] == 'sell' and grid_index > 0:
                prev_price = self.grid_prices[grid_index - 1]
                self._place_buy_order(prev_price)
                
                profit = (grid_price - prev_price) * order_info['size']
                self.total_profit += profit
        except Exception as e:
            print(f"Error handling filled order: {e}")
    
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
            'active_orders_count': len(self.active_orders)
        }
    
    def get_active_orders(self):
        return list(self.active_orders.values())
