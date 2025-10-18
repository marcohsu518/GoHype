from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os
from dotenv import load_dotenv
from grid_trader import GridTrader
from hyperliquid_client import HyperliquidClient
from volatility_analyzer import VolatilityAnalyzer

load_dotenv()

# Configure Flask to serve built frontend files
app = Flask(__name__, static_folder='../dist', static_url_path='')
CORS(app)

grid_trader = None
hl_client = None

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok'})

@app.route('/api/connect', methods=['POST'])
def connect():
    global hl_client
    try:
        data = request.json
        wallet_address = data.get('wallet_address')
        private_key = data.get('private_key')
        is_mainnet = data.get('is_mainnet', False)
        
        if not wallet_address or not private_key:
            return jsonify({'error': 'Wallet address and private key required'}), 400
        
        if not wallet_address.startswith('0x'):
            return jsonify({'error': 'Invalid wallet address format. Must start with 0x'}), 400
        
        print(f"Attempting to connect to {'Mainnet' if is_mainnet else 'Testnet'}")
        print(f"Wallet: {wallet_address}")
        
        try:
            hl_client = HyperliquidClient(wallet_address, private_key, is_mainnet)
            
            # For spot trading, get spot account balance
            spot_balance = hl_client.get_spot_balance()
            
            print(f"Successfully connected! Spot balance: ${spot_balance.get('total_usd', 0):.2f} USD")
            
            return jsonify({
                'success': True,
                'account': {
                    'address': wallet_address,
                    'balance': spot_balance.get('total_usd', 0),
                    'balances': spot_balance.get('balances', [])
                }
            })
        except ValueError as ve:
            print(f"ValueError during connection: {str(ve)}")
            return jsonify({'error': f'Invalid credentials: {str(ve)}'}), 400
        except Exception as conn_err:
            print(f"Connection error: {str(conn_err)}")
            error_msg = str(conn_err)
            if 'private key' in error_msg.lower():
                return jsonify({'error': 'Invalid private key format'}), 400
            elif 'network' in error_msg.lower() or 'connection' in error_msg.lower():
                return jsonify({'error': 'Unable to connect to Hyperliquid API. Please check your internet connection.'}), 500
            else:
                return jsonify({'error': f'Connection failed: {error_msg}'}), 500
            
    except Exception as e:
        print(f"Unexpected error in connect endpoint: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@app.route('/api/start_grid', methods=['POST'])
def start_grid():
    global grid_trader, hl_client
    
    if not hl_client:
        return jsonify({'error': 'Not connected to Hyperliquid'}), 400
    
    try:
        data = request.json
        symbol = data.get('symbol')
        lower_price = float(data.get('lower_price'))
        upper_price = float(data.get('upper_price'))
        grid_levels = int(data.get('grid_levels'))
        total_investment = float(data.get('total_investment'))
        
        if grid_trader and grid_trader.is_running:
            return jsonify({'error': 'Grid trader already running'}), 400
        
        # Create grid trader for spot trading (is_spot=True)
        grid_trader = GridTrader(
            client=hl_client,
            symbol=symbol,
            lower_price=lower_price,
            upper_price=upper_price,
            grid_levels=grid_levels,
            total_investment=total_investment,
            is_spot=True  # Enable spot trading
        )
        
        print(f"Starting grid trader for {symbol}")
        print(f"Price range: {lower_price} - {upper_price}")
        print(f"Grid levels: {grid_levels}")
        print(f"Investment: {total_investment}")
        
        grid_trader.start()
        
        return jsonify({
            'success': True,
            'message': 'Grid trading started',
            'config': grid_trader.get_config()
        })
    except Exception as e:
        print(f"Error starting grid: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/stop_grid', methods=['POST'])
def stop_grid():
    global grid_trader
    
    if not grid_trader:
        return jsonify({'error': 'No active grid trader'}), 400
    
    try:
        grid_trader.stop()
        return jsonify({'success': True, 'message': 'Grid trading stopped'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/status', methods=['GET'])
def get_status():
    global grid_trader, hl_client
    
    if not hl_client:
        return jsonify({'connected': False})
    
    status = {
        'connected': True,
        'trading': grid_trader.is_running if grid_trader else False
    }
    
    if grid_trader:
        status.update({
            'config': grid_trader.get_config(),
            'stats': grid_trader.get_stats(),
            'orders': grid_trader.get_active_orders()
        })
    
    return jsonify(status)

@app.route('/api/price/<symbol>', methods=['GET'])
def get_price(symbol):
    global hl_client
    
    if not hl_client:
        return jsonify({'error': 'Not connected'}), 400
    
    try:
        price = hl_client.get_current_price(symbol)
        return jsonify({'symbol': symbol, 'price': price})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/spot-pairs', methods=['GET'])
def get_spot_pairs():
    global hl_client
    
    if not hl_client:
        return jsonify({'error': 'Not connected'}), 400
    
    try:
        spot_pairs = hl_client.get_spot_pairs()
        return jsonify({
            'success': True,
            'pairs': spot_pairs,
            'count': len(spot_pairs)
        })
    except Exception as e:
        print(f"Error fetching spot pairs: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/balance', methods=['GET'])
def get_balance():
    global hl_client
    
    if not hl_client:
        return jsonify({'error': 'Not connected'}), 400
    
    try:
        # For spot trading, fetch spot account balance
        spot_balance_data = hl_client.get_spot_balance()
        balance = float(spot_balance_data.get('total_usd', 0))
        
        print(f"Spot balance fetched: ${balance:.2f} USD")
        print(f"Balance details: {spot_balance_data.get('balances', [])}")
        
        return jsonify({
            'success': True,
            'balance': balance,
            'balances': spot_balance_data.get('balances', [])
        })
    except Exception as e:
        print(f"Error fetching balance: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/volatility-analysis', methods=['POST'])
def volatility_analysis():
    """
    Analyze historical volatility and recommend optimal grid parameters.
    
    Request body:
        symbol: Trading pair (e.g., "HYPE/USDC")
        lookback_days: Days of historical data (default: 90)
        interval: Candle interval (default: "1d")
        k_factor: Volatility multiplier (default: 1.5)
        target_profit: Target profit per trade % (default: 1.0)
    """
    global hl_client
    
    if not hl_client:
        return jsonify({'error': 'Not connected to Hyperliquid'}), 400
    
    try:
        data = request.json
        symbol = data.get('symbol')
        lookback_days = int(data.get('lookback_days', 90))
        interval = data.get('interval', '1d')
        k_factor = float(data.get('k_factor', 1.5))
        target_profit = float(data.get('target_profit', 1.0)) / 100  # Convert % to decimal
        
        if not symbol:
            return jsonify({'error': 'Symbol required'}), 400
        
        # Fetch historical candle data
        print(f"Fetching historical data for {symbol}...")
        candles = hl_client.get_historical_candles(
            symbol=symbol,
            interval=interval,
            lookback_days=lookback_days
        )
        
        if not candles:
            return jsonify({'error': 'No historical data available for this symbol'}), 404
        
        # Analyze volatility and generate recommendations
        analyzer = VolatilityAnalyzer(candles)
        recommendations = analyzer.recommend_grid_parameters(
            k_factor=k_factor,
            target_profit_per_trade=target_profit
        )
        
        # Get full volatility report
        report = analyzer.get_volatility_report()
        
        return jsonify({
            'success': True,
            'symbol': symbol,
            'recommendations': recommendations,
            'report': report,
            'config': {
                'lookback_days': lookback_days,
                'interval': interval,
                'k_factor': k_factor
            }
        })
    except Exception as e:
        print(f"Error in volatility analysis: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    """Serve the frontend application (catch-all for non-API routes)"""
    # Don't catch API routes
    if path.startswith('api/'):
        return jsonify({'error': 'Not found'}), 404
    
    # If requesting a static file that exists, serve it
    if path != "" and os.path.exists(os.path.join(app.static_folder, path)):
        return send_from_directory(app.static_folder, path)
    
    # Otherwise, serve index.html for client-side routing
    return send_from_directory(app.static_folder, 'index.html')

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
