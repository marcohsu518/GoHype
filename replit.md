# Hyperliquid Grid Trading Bot

## Overview
This project is a grid trading bot for the Hyperliquid DEX, designed to automate buy and sell orders at predefined price levels. Its primary purpose is to capitalize on market volatility by executing numerous small trades, aiming for consistent profit generation. The bot provides a user-friendly interface for configuration and real-time monitoring of trading activities on Hyperliquid spot markets.

## User Preferences
I want iterative development. I prefer detailed explanations. Ask before making major changes. Do not make changes to the folder Z. Do not make changes to the file Y.

## System Architecture
The application features a decoupled architecture with a Python/Flask backend for core trading logic and a React/Vite frontend for the user interface.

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

## External Dependencies
- **Hyperliquid DEX API**: For all trading operations, market data, and account information.
- **Python Libraries**: `pandas`, `numpy`, `scipy` for statistical computations in volatility analysis.