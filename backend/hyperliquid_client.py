from hyperliquid.info import Info
from hyperliquid.exchange import Exchange
from hyperliquid.utils import constants
import eth_account
from eth_account.signers.local import LocalAccount

class HyperliquidClient:
    def __init__(self, wallet_address, private_key, is_mainnet=False):
        self.wallet_address = wallet_address
        self.is_mainnet = is_mainnet
        
        base_url = constants.MAINNET_API_URL if is_mainnet else constants.TESTNET_API_URL
        
        account: LocalAccount = eth_account.Account.from_key(private_key)
        
        self.info = Info(base_url, skip_ws=True)
        self.exchange = Exchange(account, base_url)
    
    def get_spot_balance(self):
        """Get spot account balances and calculate total USD value"""
        spot_state = self.info.spot_user_state(self.wallet_address)
        balances = spot_state.get('balances', [])
        
        # Calculate total USD value from all spot balances
        total_usd = 0.0
        balance_details = []
        
        for balance in balances:
            coin = balance.get('coin', '')
            total = float(balance.get('total', 0))
            hold = float(balance.get('hold', 0))
            available = total - hold
            
            balance_details.append({
                'coin': coin,
                'total': total,
                'hold': hold,
                'available': available
            })
            
            # For USDC, use direct value; for other tokens, we'd need to get their USD price
            if coin == 'USDC':
                total_usd += total
            else:
                # Try to get the USD value by fetching the token's price
                try:
                    # For spot tokens, try to get price in terms of USDC
                    price = self.get_current_price(coin)
                    total_usd += total * price
                except:
                    # If we can't get the price, skip it or log
                    print(f"Could not get price for {coin}, skipping USD valuation")
        
        return {
            'address': self.wallet_address,
            'total_usd': total_usd,
            'balances': balance_details
        }
    
    def get_current_price(self, symbol):
        """Get current price for a spot pair symbol"""
        all_mids = self.info.all_mids()
        
        # Try exact symbol match first (e.g., "HYPE/USDC")
        if symbol in all_mids:
            return float(all_mids[symbol])
        
        # Try with /USDC suffix for spot pairs
        spot_symbol = f"{symbol}/USDC" if '/' not in symbol else symbol
        if spot_symbol in all_mids:
            return float(all_mids[spot_symbol])
        
        # Try finding by base token name (for tokens that might have different formatting)
        for key, price in all_mids.items():
            if key.startswith(symbol) and '/' in key:
                return float(price)
        
        # If still not found, log available keys for debugging
        print(f"Symbol {symbol} not found. Available symbols: {list(all_mids.keys())[:10]}...")
        raise ValueError(f"Symbol {symbol} not found in market data")
    
    def get_order_book(self, symbol):
        l2_snapshot = self.info.l2_snapshot(symbol)
        return l2_snapshot
    
    def place_order(self, symbol, is_buy, size, price):
        """Place a spot limit order (GTC - Good Til Canceled)"""
        # Use the full symbol as-is for spot orders (e.g., "HYPE/USDC")
        order_result = self.exchange.order(
            symbol,
            is_buy,
            size,
            price,
            {"limit": {"tif": "Gtc"}}
        )
        return order_result
    
    def cancel_order(self, symbol, oid):
        # For spot orders, use the same format as placing (e.g., "HYPE/USDC")
        # This ensures the SDK correctly identifies it as a spot order
        print(f"DEBUG cancel_order: Canceling {symbol}, OID: {oid}")
        
        cancel_result = self.exchange.cancel(symbol, oid)
        
        # Log the actual result to see if it's really succeeding
        print(f"DEBUG cancel_order: API response: {cancel_result}")
        
        # Check if the result contains an error
        if cancel_result and 'response' in cancel_result:
            response_data = cancel_result['response'].get('data', {})
            if 'statuses' in response_data:
                for status in response_data['statuses']:
                    if 'error' in status:
                        print(f"ERROR: Cancel failed for OID {oid}: {status['error']}")
                        return None
        
        return cancel_result
    
    def get_open_orders(self, user=None):
        if user is None:
            user = self.wallet_address
        open_orders = self.info.open_orders(user)
        return open_orders
    
    def cancel_all_orders(self, symbol):
        open_orders = self.get_open_orders()
        results = []
        
        # Extract base symbol (remove /USDC if present)
        base_symbol = symbol.split('/')[0] if '/' in symbol else symbol
        print(f"Canceling orders for symbol: {symbol} (base: {base_symbol})")
        print(f"Found {len(open_orders)} open orders total")
        
        # SIMPLE APPROACH: Cancel ALL orders and let the exchange figure it out
        # This is safer than trying to match by token index which seems unreliable
        for order in open_orders:
            order_oid = order.get('oid')
            order_coin = order.get('coin', '')
            print(f"Attempting to cancel order {order_oid} (coin: {order_coin})")
            try:
                result = self.cancel_order(symbol, order_oid)
                results.append(result)
                print(f"  Successfully canceled order {order_oid}")
            except Exception as e:
                print(f"  Failed to cancel order {order_oid}: {e}")
        
        # Summary logging
        print(f"Cancel orders summary: Attempted to cancel {len(results)} of {len(open_orders)} orders")
        
        return results
    
    def get_asset_size_decimals(self, symbol):
        """Get the required size decimals (szDecimals) for a trading pair."""
        try:
            spot_meta = self.info.spot_meta()
            
            # Build token mapping
            tokens = {t["index"]: t["name"] for t in spot_meta["tokens"]}
            
            # Find the token by name (base symbol without /USDC)
            base_symbol = symbol.split('/')[0] if '/' in symbol else symbol
            
            # Search through tokens to find szDecimals
            for token_data in spot_meta["tokens"]:
                if token_data["name"] == base_symbol:
                    sz_decimals = token_data.get("szDecimals", 4)  # Default to 4 if not found
                    print(f"Asset {base_symbol}: szDecimals = {sz_decimals}")
                    return sz_decimals
            
            # Default to 4 decimals if not found
            print(f"Warning: Could not find szDecimals for {base_symbol}, using default 4")
            return 4
        except Exception as e:
            print(f"Error getting asset size decimals: {e}")
            return 4  # Safe default
    
    def get_spot_pairs(self):
        """Get all available spot trading pairs."""
        spot_meta = self.info.spot_meta()
        
        # Build token mapping
        tokens = {t["index"]: t["name"] for t in spot_meta["tokens"]}
        
        # Build spot pairs
        spot_pairs = []
        for pair in spot_meta["universe"]:
            base_idx = pair["tokens"][0]
            quote_idx = pair["tokens"][1]
            base = tokens.get(base_idx, "")
            quote = tokens.get(quote_idx, "")
            
            if base and quote:
                # Store both the display name and the coin name used in API
                spot_pairs.append({
                    "name": pair.get("name", f"{base}/{quote}"),
                    "display": f"{base}/{quote}",
                    "base": base,
                    "quote": quote
                })
        
        return spot_pairs
    
    def get_historical_candles(self, symbol, interval="1d", lookback_days=90):
        """
        Fetch historical OHLCV candle data for volatility analysis.
        
        Args:
            symbol: Trading pair symbol (e.g., "HYPE/USDC")
            interval: Candle interval (1m, 5m, 15m, 30m, 1h, 4h, 1d, etc.)
            lookback_days: Number of days of historical data to fetch
        
        Returns:
            List of candle dictionaries with OHLCV data
        """
        import time
        
        # Extract base symbol (e.g., "HYPE" from "HYPE/USDC")
        base_symbol = symbol.split('/')[0] if '/' in symbol else symbol
        
        # Calculate timestamps (in milliseconds)
        end_time = int(time.time() * 1000)
        start_time = end_time - (lookback_days * 24 * 60 * 60 * 1000)
        
        try:
            # Fetch candles from Hyperliquid
            # API signature: candles_snapshot(name, interval, startTime, endTime)
            candles = self.info.candles_snapshot(
                name=base_symbol,
                interval=interval,
                startTime=start_time,
                endTime=end_time
            )
            
            print(f"Fetched {len(candles)} candles for {symbol} ({interval} interval, {lookback_days} days)")
            return candles
        except Exception as e:
            print(f"Error fetching historical candles for {symbol}: {e}")
            return []
