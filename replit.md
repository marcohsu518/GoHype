# Hyperliquid Grid Trading Bot

## Overview
This project is a grid trading bot for the Hyperliquid DEX, designed to automate buy and sell orders at predefined price levels. Its primary purpose is to capitalize on market volatility by executing numerous small trades, aiming for consistent profit generation. The bot provides a user-friendly interface for configuration and real-time monitoring of trading activities on Hyperliquid spot markets.

## User Preferences
I want iterative development. I prefer detailed explanations. Ask before making major changes. Do not make changes to the folder Z. Do not make changes to the file Y.

## System Architecture
The application features a unified deployment architecture:
- **Development**: Separate backend (Flask on port 8000) and frontend (Vite on port 5000) with proxy
- **Production**: Flask serves both the built frontend and API on port 5000 (single-port deployment for Replit publishing)

**UI/UX Decisions:**
- **Authentication**: Connects to Hyperliquid (mainnet by default) using wallet and private key.
- **Spot Pairs Selection**: A dropdown menu dynamically loads available spot trading pairs from Hyperliquid.
- **Wallet Balance Display**: Real-time fetching and display of wallet balance.
- **Investment Slider**: An interactive percentage-based slider for investment amount selection.
- **Volatility-Driven Grid Configuration**:
    - Analyzes historical price data for automated grid parameter recommendations.
    - Configurable analysis parameters: lookback period (7-365 days) and timeframe (1m-1w).
    - Recommends optimal price range based on 1.5-sigma volatility bands.
    - Auto-calculates grid levels and spacing for target profit per trade.
    - Provides one-click auto-fill for grid parameters (lower/upper bounds, grid count).
    - Implements smart range adjustment to maintain minimum spacing during low volatility.
- **Grid Configuration**: Allows setting trading pair, price range, grid levels, and investment.
- **Real-time Monitoring**: Displays live price updates, active orders, and profit tracking.
- **Grid Visualization**: An interactive chart visualizes grid levels and current price.
- **Error Handling**: Clear error messages and retry functionality for API failures.

**Technical Implementations & Feature Specifications:**
- **Backend (Python/Flask)**: Handles trading engine logic, Hyperliquid API interactions, and grid strategy implementation.
    - API endpoints for connection, fetching spot pairs, balance, volatility analysis, and grid control.
    - Implements an inventory-aware spot grid strategy:
        1. **Initial Setup**: Places BUY orders only below the current price.
        2. **Buy Fills**: When a buy order fills, a corresponding SELL order is placed one level above.
        3. **Sell Fills**: When a sell order fills, a new BUY order is placed one level below.
        4. **Profit Realization**: Profits are realized from the price difference between buy and sell levels.
        5. **State Reconciliation**: Periodically syncs internal state with actual exchange orders (every 30 seconds).
    - Ensures orders meet Hyperliquid's minimum $10 USD value and correct decimal precision.
    - Private keys are stored in memory only.
- **Frontend (React/Vite)**: Provides the web interface for user interaction and visualization.
    - Utilizes Recharts for grid visualization.

## Recent Changes

- 2025-10-18: **FIXED PUBLISHED DEPLOYMENT 404 ERROR** ✅
  - **Root cause**: Published Replit apps only expose ONE port, but we had backend (port 8000) and frontend (port 5000) running separately
  - **Problem**: In development, Vite proxy forwards `/api` requests to backend, but this proxy doesn't exist in published version
  - **Solution**: Configured Flask to serve built Vite static files from `dist` folder, running everything on port 5000
  - **Implementation**:
    - Updated Flask to use `static_folder='../dist'` and `static_url_path=''`
    - Added catch-all route to serve `index.html` for client-side routing (avoiding API route conflicts)
    - Configured deployment with build step (`npm run build`) and run step (`python backend/app.py`)
    - Changed Flask port from 8000 to 5000 and disabled debug mode for production
  - **Result**: App now works in published mode with single-port deployment (Autoscale compatible) ✅

- 2025-10-17: **FIXED ORDER FILL PRECISION ISSUE (v2)** ✅
  - **Root cause**: After buy order fills, bot tried to sell using total inventory across ALL buys, not just the amount from the specific order that filled
  - **Previous flawed fix**: Used `self.base_inventory` (total inventory) which caused bot to try selling more than what was received in a single order
  - **Example**: 1st buy fills → 0.289 HYPE, 2nd buy fills → 0.289 HYPE (total: 0.578 HYPE). Bot tried to sell 0.58 HYPE for the 2nd fill, causing insufficient balance error
  - **Correct solution**: Track inventory before/after balance refresh to calculate exact amount received from THIS specific order fill
  - **Implementation**: Stores `inventory_before`, refreshes balances, calculates `inventory_change = inventory_after - inventory_before`, then sells only that change amount
  - **Result**: Each buy order now correctly triggers a sell order for exactly the amount that was received, not the total inventory ✅

- 2025-10-17: **FIXED RECONCILIATION MINIMUM ORDER VALUE BUG** ✅
  - **Root cause**: Reconciliation tried to re-place buy orders without checking if they met Hyperliquid's $10 USD minimum value requirement
  - **Problem**: Bot spammed rejected orders when grid spacing was too tight or price was too low
  - **Solution**: Added order value validation (price × size ≥ $10) before attempting to re-place buy orders
  - **Implementation**: Reconciliation now calculates order value and skips re-placement if below $10, with informative logging
  - **Result**: Bot no longer spams rejected orders; only places valid orders that meet exchange requirements ✅

## External Dependencies
- **Hyperliquid DEX API**: For all trading operations, market data, and account information.
- **Python Libraries**: `pandas`, `numpy`, `scipy` for statistical computations in volatility analysis.