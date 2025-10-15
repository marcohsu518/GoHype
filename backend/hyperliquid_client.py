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
    
    def get_account_state(self):
        user_state = self.info.user_state(self.wallet_address)
        return {
            'address': self.wallet_address,
            'balance': user_state.get('marginSummary', {}).get('accountValue', 0),
            'positions': user_state.get('assetPositions', [])
        }
    
    def get_current_price(self, symbol):
        all_mids = self.info.all_mids()
        
        # Try exact symbol match first (for perps)
        if symbol in all_mids:
            return float(all_mids[symbol])
        
        # For spot pairs, try finding by base token name
        # Spot pairs might be keyed as "@1", "@2", etc. or with full pair names
        for key, price in all_mids.items():
            # Check if the key starts with the symbol
            if key.startswith(symbol):
                return float(price)
        
        # If still not found, log available keys for debugging
        print(f"Symbol {symbol} not found. Available symbols: {list(all_mids.keys())[:10]}...")
        raise ValueError(f"Symbol {symbol} not found in market data")
    
    def get_order_book(self, symbol):
        l2_snapshot = self.info.l2_snapshot(symbol)
        return l2_snapshot
    
    def place_order(self, symbol, is_buy, size, price, reduce_only=False):
        order_result = self.exchange.order(
            symbol,
            is_buy,
            size,
            price,
            {"limit": {"tif": "Gtc"}},
            reduce_only=reduce_only
        )
        return order_result
    
    def cancel_order(self, symbol, oid):
        cancel_result = self.exchange.cancel(symbol, oid)
        return cancel_result
    
    def get_open_orders(self, user=None):
        if user is None:
            user = self.wallet_address
        open_orders = self.info.open_orders(user)
        return open_orders
    
    def cancel_all_orders(self, symbol):
        open_orders = self.get_open_orders()
        results = []
        for order in open_orders:
            if order['coin'] == symbol:
                result = self.cancel_order(symbol, order['oid'])
                results.append(result)
        return results
    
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
