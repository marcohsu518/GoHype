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
        # For spot orders, use only the base symbol (e.g., "HYPE" not "HYPE/USDC")
        base_symbol = symbol.split('/')[0] if '/' in symbol else symbol
        print(f"DEBUG place_order: symbol={symbol}, using base_symbol={base_symbol} for API call")
        
        order_result = self.exchange.order(
            base_symbol,  # Use base symbol only
            is_buy,
            size,
            price,
            {"limit": {"tif": "Gtc"}}
        )
        return order_result
    
    def cancel_order(self, symbol, oid):
        # For spot orders, use only the base symbol (e.g., "HYPE" not "HYPE/USDC")
        base_symbol = symbol.split('/')[0] if '/' in symbol else symbol
        cancel_result = self.exchange.cancel(base_symbol, oid)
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
        
        # Get token name to index mapping from spot metadata (reverse mapping)
        try:
            spot_meta = self.info.spot_meta()
            # Map name to token index (e.g., "HYPE" -> index)
            name_to_token_index = {t["name"]: t["index"] for t in spot_meta["tokens"]}
            # Also map index to name for debugging
            index_to_name = {t["index"]: t["name"] for t in spot_meta["tokens"]}
            
            # Get the token index for our base symbol
            target_token_index = name_to_token_index.get(base_symbol)
            if target_token_index is not None:
                print(f"Target token: {base_symbol} -> index {target_token_index}")
            else:
                print(f"Warning: Could not find token index for {base_symbol}")
        except Exception as e:
            print(f"Warning: Could not load token mapping: {e}")
            name_to_token_index = {}
            index_to_name = {}
            target_token_index = None
        
        matched_orders = []
        for order in open_orders:
            # Get the coin field (e.g., "@107")
            order_coin = order.get('coin', '')
            order_oid = order.get('oid')
            
            # Check if this order matches our symbol
            is_match = False
            
            # Method 1: Direct string match
            if order_coin == base_symbol or order_coin == symbol:
                is_match = True
            
            # Method 2: Token index match (if coin starts with '@')
            if not is_match and order_coin.startswith('@') and target_token_index is not None:
                try:
                    order_token_index = int(order_coin[1:])
                    if order_token_index == target_token_index:
                        is_match = True
                        order_token_name = index_to_name.get(order_token_index, "unknown")
                        print(f"Matched order {order_oid}: coin='{order_coin}' (index {order_token_index} = {order_token_name})")
                except ValueError:
                    pass
            
            if is_match:
                matched_orders.append(order)
                result = self.cancel_order(base_symbol, order_oid)
                results.append(result)
        
        # Summary logging
        print(f"Cancel orders summary: Found {len(open_orders)} total, canceled {len(results)} for {symbol}")
        if len(matched_orders) > 0:
            print(f"  Canceled OIDs: {[o['oid'] for o in matched_orders[:5]]}" + (" ..." if len(matched_orders) > 5 else ""))
        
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
