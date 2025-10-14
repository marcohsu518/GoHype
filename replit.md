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
- **Authentication**: Connect to Hyperliquid testnet/mainnet with wallet and private key
- **Grid Configuration**: Set trading pair, price range, grid levels, and investment amount
- **Automated Trading**: Places buy orders below current price, sell orders above
- **Real-time Monitoring**: Live price updates, active orders, and profit tracking
- **Grid Visualization**: Interactive chart showing grid levels and current price

## Grid Trading Strategy
The bot divides a price range into equal grid levels and:
1. Places buy orders at levels below the current price
2. Places sell orders at levels above the current price
3. When a buy order fills, places a sell order one level up
4. When a sell order fills, places a buy order one level down
5. Profits from the price difference between grid levels

## API Endpoints
- `POST /api/connect`: Connect to Hyperliquid with credentials
- `POST /api/start_grid`: Start grid trading with configuration
- `POST /api/stop_grid`: Stop grid trading and cancel all orders
- `GET /api/status`: Get bot status, stats, and active orders
- `GET /api/price/<symbol>`: Get current price for a symbol

## Usage
1. Enter your Hyperliquid wallet address and private key
2. Choose testnet (default) or mainnet
3. Configure grid parameters:
   - Trading pair (e.g., ETH)
   - Lower and upper price bounds
   - Number of grid levels
   - Total investment amount
4. Click "Start Grid Trading" to begin
5. Monitor profits and active orders in real-time
6. Click "Stop Grid Trading" to end and cancel all orders

## Security Notes
- Private keys are stored in memory only, never persisted
- Always test on testnet first before using mainnet
- Use dedicated trading wallets, not your main holdings
- Grid trading works best in ranging markets

## Recent Changes
- 2025-10-14: Initial implementation with full grid trading functionality
  - Fixed critical grid rebalancing bug that could cause duplicate orders
  - Implemented proper grid level tracking to prevent order stacking
  - Configured frontend-backend communication for Replit environment
  - Added comprehensive documentation and usage guides
