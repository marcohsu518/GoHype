# Hyperliquid Grid Trading Bot

## Overview
A grid trading bot for Hyperliquid DEX that automatically places buy and sell orders at predefined price levels to profit from market volatility.

## Project Structure
- **Backend (Python/Flask)**: Trading engine and API server running on port 8000
  - `backend/app.py`: Main Flask application with REST API endpoints
  - `backend/hyperliquid_client.py`: Hyperliquid API client wrapper
  - `backend/grid_trader.py`: Grid trading strategy implementation

- **Frontend (React/Vite)**: Web interface running on port 5000
  - `src/App.jsx`: Main application component
  - `src/components/GridChart.jsx`: Grid visualization with Recharts

## Features
- **Authentication**: Connect to Hyperliquid testnet/mainnet with wallet and private key (mainnet by default)
- **Spot Pairs Selection**: Dropdown menu showing all available spot trading pairs from Hyperliquid
- **Wallet Balance Display**: Real-time wallet balance fetching and display
- **Investment Slider**: Interactive percentage-based slider to select investment amount from wallet balance
- **Volatility-Driven Grid Configuration**: 🎯 Statistical analysis of historical price data for automated grid parameter recommendations
  - **Configurable Analysis Parameters**: 
    - Lookback period: 7-365 days (default: 90)
    - Timeframe: 1m, 5m, 15m, 30m, 1h, 4h, 1d, 1w (default: 1d)
  - Fetches historical OHLCV data from Hyperliquid based on user settings
  - Calculates volatility using standard deviation of log returns
  - Recommends optimal price range based on 1.5-sigma volatility bands
  - Auto-calculates grid levels and spacing for target profit per trade
  - Displays touch probability and data quality metrics
  - One-click auto-fill of grid parameters (lower/upper bounds, grid count)
  - **Smart Range Adjustment**: Automatically widens bounds when volatility is too low to maintain minimum spacing
- **Grid Configuration**: Set trading pair, price range, grid levels, and investment amount
- **Automated Trading**: Places buy orders below current price, sell orders above
- **Real-time Monitoring**: Live price updates, active orders, and profit tracking
- **Grid Visualization**: Interactive chart showing grid levels and current price
- **Error Handling**: Clear error messages and retry functionality for API failures

## Grid Trading Strategy (Spot Markets)
**IMPORTANT: Spot trading strategy - you can only sell what you own!**

The bot uses an inventory-aware grid strategy:
1. **Initial Setup**: Places BUY orders ONLY at levels below the current price (cannot sell without inventory)
2. **Buy Fills**: When a buy order fills → Acquire inventory → Immediately place a SELL order one level above with the same size
3. **Sell Fills**: When a sell order fills → Inventory sold → Place a new BUY order one level below to re-accumulate
4. **Profit Realization**: Earn the price difference between buy and sell levels
5. **State Reconciliation**: Every 30 seconds, sync internal state with actual exchange orders

**Key Differences from Perpetual Markets:**
- ✅ Spot: Can only sell owned assets (inventory tracking required)
- ❌ Perpetual: Can open short positions without owning (not applicable here)

## API Endpoints
- `POST /api/connect`: Connect to Hyperliquid with credentials
- `GET /api/spot-pairs`: Fetch all available spot trading pairs from Hyperliquid
- `GET /api/balance`: Get current wallet balance from Hyperliquid
- `POST /api/volatility-analysis`: 🎯 Analyze historical volatility and recommend grid parameters
  - **Request parameters**:
    - `lookback_days`: Number of days of historical data (7-365, default: 90)
    - `interval`: Candle timeframe (1m, 5m, 15m, 30m, 1h, 4h, 1d, 1w, default: "1d")
    - `k_factor`: Volatility band multiplier (default: 1.5)
    - `target_profit`: Target profit per trade in % (default: 1.0)
  - Fetches historical OHLCV candle data from Hyperliquid
  - Calculates volatility using log returns standard deviation
  - Returns recommendations: price range, grid levels, spacing, probability metrics
- `POST /api/start_grid`: Start grid trading with configuration
- `POST /api/stop_grid`: Stop grid trading and cancel all orders
- `GET /api/status`: Get bot status, stats, and active orders
- `GET /api/price/<symbol>`: Get current price for a symbol (improved for spot pairs)

## Usage
1. Enter your Hyperliquid wallet address and private key
2. Mainnet is selected by default (uncheck for testnet)
3. Click "Connect" to authenticate with Hyperliquid
4. After connection:
   - Trading pairs automatically load in dropdown menu
   - Wallet balance is fetched and displayed
5. Select a spot trading pair from the dropdown menu
6. Configure grid parameters:
   - Lower and upper price bounds
   - Number of grid levels
   - Use the slider to select investment amount (1-100% of wallet balance)
   - **Important**: Each order must be at least $10 USD (Hyperliquid requirement)
   - The bot will automatically adjust order sizes to meet this minimum
7. Click "Start Grid Trading" to begin
8. Monitor profits and active orders in real-time
9. Click "Stop Grid Trading" to end and cancel all orders

## Security Notes
- Private keys are stored in memory only, never persisted
- Always test on testnet first before using mainnet
- Use dedicated trading wallets, not your main holdings
- Grid trading works best in ranging markets

## Recent Changes
- 2025-10-17: **FIXED RECONCILIATION $10 MINIMUM ORDER VALUE BUG** ✅
  - **Root cause**: During state reconciliation, bot attempted to re-place buy orders without checking if order value met Hyperliquid's $10 minimum requirement
  - **Symptom**: Bot persistently tried to place orders worth $9.90 at certain price levels, getting rejected each time
  - **Solution**: Added order value validation (price × size ≥ $10) before attempting to re-place buy orders
  - **Implementation**: Reconciliation now calculates order value and skips re-placement if below $10, with informative logging
  - **Result**: Bot no longer spams rejected orders; only places valid orders that meet exchange requirements ✅

- 2025-10-17: **FIXED ORDER FILL PRECISION ISSUE** ✅
  - **Root cause**: After buy order fills, bot tried to sell the original order size (e.g., 0.29 HYPE) but actual received amount was slightly different (e.g., 0.28988401 HYPE) due to exchange precision/rounding
  - **Solution**: Modified sell order placement to use actual inventory balance instead of original order size
  - **Implementation**: After buy fills, bot now uses `self.base_inventory` (actual amount received) for paired sell order
  - **Result**: Sell orders now successfully placed after buy fills, fixing the "Insufficient balance" error ✅

- 2025-10-16: **CONFIGURABLE VOLATILITY ANALYSIS PARAMETERS** 🎯 ✅
  - **Feature**: User-configurable lookback period and timeframe for volatility analysis
  - **Frontend**: Added input fields for lookback period (7-365 days) and timeframe (1m to 1w)
  - **Backend**: API now accepts configurable `lookback_days` and `interval` parameters
  - **Fixed**: Corrected Hyperliquid API parameter name (`coin` → `name`) in candles_snapshot()
  - **UX**: Volatility panel now displays configuration used (e.g., "1d candles, 90 day lookback")
  - **Result**: Users can customize volatility analysis based on their trading strategy ✅

- 2025-10-16: **VOLATILITY-DRIVEN GRID CONFIGURATION** 🎯 ✅
  - **Feature**: Statistical analysis of historical price data for probability-based grid deployment
  - **Backend**: Added `volatility_analyzer.py` module with log returns and volatility calculations
  - **Historical Data**: Implemented `get_historical_candles()` in HyperliquidClient using Hyperliquid SDK
  - **API Endpoint**: Added `/api/volatility-analysis` for real-time volatility analysis
  - **Dependencies**: Installed pandas, numpy, scipy for statistical computations
  - **Frontend**: Auto-configure button fetches volatility analysis and pre-fills grid parameters
  - **UI Enhancement**: Beautiful volatility panel showing metrics (volatility %, range, spacing, probability)
  - **Fire-and-Forget UX**: One-click analysis auto-populates optimal lower/upper bounds and grid count
  - **Statistical Approach**: Uses 1.5-sigma volatility bands with configurable k-factor and target profit
  - **Smart Range Adjustment**: Automatically widens bounds when volatility too low for minimum spacing
  - **Result**: Users can now deploy grids with minimal input based on historical market behavior ✅


- 2025-10-15: **FIXED CANCEL ORDERS TOKEN INDEX MAPPING** ✅
  - **Root cause**: Hyperliquid API returns order `coin` field as token index (e.g., "@107") instead of symbol name (e.g., "HYPE")
  - **Solution**: Implemented token index to symbol name mapping using Hyperliquid spot metadata
  - **Implementation**: Load spot_meta, build index-to-name map (107 → "HYPE"), convert "@107" to "HYPE" before matching
  - **Result**: Orders now successfully canceled when clicking "Stop Grid Trading" ✅

- 2025-10-15: **INVESTIGATED CANCEL ORDERS AND SPOT PAIRS DISPLAY**
  - **Issue 1 - Cancel Orders**: Added diagnostic logging to `cancel_all_orders` function for troubleshooting
  - **Solution 1**: Implemented summary logging showing total orders found, count canceled, and sample OIDs
  - **Issue 2 - Spot Pairs Disappearing**: Trading pairs dropdown showed "Retry Loading Pairs" after running for a while
  - **Solution 2**: Preserved spot pairs array when API errors occur, preventing UI from breaking
  - **Result**: Better diagnostics for order cancellation and stable trading pairs display ✅

- 2025-10-15: **FIXED GRID REBALANCING** ✅
  - **Issue**: When price crosses above grid levels and returns, buy orders weren't being re-placed
  - **Solution**: Enhanced reconciliation to automatically re-place buy orders at empty grid levels below current price
  - **Stop Function**: Confirmed to ONLY cancel outstanding orders, does NOT liquidate positions
  - **Design**: Users maintain full control over their held inventory and can close positions manually on exchange
  - **Result**: Grid now properly rebalances after price movements ✅

- 2025-10-15: **FIXED ORDER SIZE PRECISION REQUIREMENT** ✅
  - **Root cause 1**: Orders were too small (< $1 each), below Hyperliquid's $10 minimum order value
  - **Solution 1**: Implemented automatic order size adjustment to meet $10 USD minimum requirement
  - **Root cause 2**: Order sizes had wrong decimal precision - HYPE requires exactly 2 decimals (szDecimals=2)
  - **Solution 2**: Automatically fetch asset-specific size precision from Hyperliquid metadata API
  - **Implementation**: Orders now dynamically rounded to correct precision (e.g., 0.33 HYPE instead of 0.3304)
  - **Result**: Orders successfully post to Hyperliquid exchange ✅

- 2025-10-15: **COMPLETE GRID STRATEGY REDESIGN FOR SPOT MARKETS** ⚠️
  - **Fixed fundamental flaw**: Previous logic incorrectly tried to sell without inventory (impossible in spot trading)
  - **Inventory tracking**: Added base token and USDC balance tracking with real-time sync from Hyperliquid
  - **Correct initial orders**: Now ONLY places BUY orders below current price (no sell orders without inventory)
  - **Paired order logic**: Buy fills → Place sell one level above | Sell fills → Place buy one level below
  - **API response validation**: Comprehensive error checking to verify orders actually post to exchange
  - **State reconciliation**: Every 30 seconds, sync internal state with actual exchange orders
  - **Enhanced logging**: Detailed order flow tracking with success/error messages

- 2025-10-15: **SPOT-ONLY TRADING FOCUS** - Removed all perpetual futures influences
  - **Cleaned up codebase**: Removed `get_account_state()` method that fetched perpetual/margin data
  - **Spot order placement**: Removed `reduce_only` parameter (perpetual-specific) from `place_order()`
  - **Connection flow**: Updated `/api/connect` to use `get_spot_balance()` instead of perpetual account state
  - **Price fetching**: Updated `get_current_price()` to prioritize spot pair format (symbol/USDC)
  - **Symbol handling**: Grid trader auto-converts base symbols (e.g., "HYPE") to spot pairs ("HYPE/USDC")
  - **Order parameters**: Size and price passed as floats (SDK converts to strings internally)
  - **Trading symbol logic**: Added `trading_symbol` attribute to handle spot pair format correctly
  - **Comprehensive logging**: Added detailed debug output for order placement troubleshooting
  - **Fixed order placement bug**: Changed from passing string parameters to floats for SDK compatibility
  - **Fixed price precision**: Added automatic rounding to 5 significant figures to prevent "float_to_wire rounding" errors

- 2025-10-15: Major UX improvements
  - **Mainnet Default**: Changed default connection to mainnet instead of testnet
  - **Wallet Balance**: Added real-time wallet balance fetching and display
  - **Investment Slider**: Replaced manual input with percentage-based slider (1-100% of balance)
  - **Price Display Fix**: Improved price fetching to handle both perpetual and spot pairs correctly
  - **Spot Pairs Dropdown**: Implemented backend endpoint to fetch available spot pairs from Hyperliquid API
  - Replaced text input with dropdown menu for easier pair selection
  - Added proper error handling with retry functionality for failed API calls
  - Enhanced UX with loading states and helpful error messages
  
- 2025-10-14: Initial implementation with full grid trading functionality
  - Fixed critical grid rebalancing bug that could cause duplicate orders
  - Implemented proper grid level tracking to prevent order stacking
  - Configured frontend-backend communication for Replit environment
  - Added comprehensive documentation and usage guides
