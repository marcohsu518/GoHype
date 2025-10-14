# Hyperliquid Grid Trading Bot

A professional grid trading bot for Hyperliquid DEX that automatically places buy and sell orders at predefined price levels to profit from market volatility.

## Features

- **Smart Grid Trading**: Automated buy/sell orders at multiple price levels
- **Real-time Monitoring**: Live price updates and order tracking
- **Interactive Dashboard**: Visual grid representation with Recharts
- **Profit Tracking**: Automatic calculation of trading profits
- **Testnet Support**: Safe testing environment before mainnet trading
- **Secure**: Private keys stored in memory only, never persisted

## How Grid Trading Works

Grid trading is a strategy that profits from market volatility in ranging markets:

1. **Set Price Range**: Define upper and lower price bounds
2. **Create Grid Levels**: Divide the range into equal price levels
3. **Place Initial Orders**: 
   - Buy orders at levels below current price
   - Sell orders at levels above current price
4. **Automatic Rebalancing**: 
   - When a buy order fills → place sell order one level up
   - When a sell order fills → place buy order one level down
5. **Capture Profits**: Profit from the price difference between grid levels

## Getting Started

### Prerequisites

- Hyperliquid wallet address
- Private key for your wallet
- Testnet funds (for testing) or mainnet funds (for live trading)

### Usage

1. **Connect to Hyperliquid**
   - Enter your wallet address
   - Enter your private key
   - Choose testnet (recommended for first use) or mainnet
   - Click "Connect"

2. **Configure Grid Parameters**
   - **Trading Pair**: Symbol to trade (e.g., ETH, BTC)
   - **Lower Price**: Minimum price for the grid
   - **Upper Price**: Maximum price for the grid
   - **Grid Levels**: Number of price levels (more levels = more orders)
   - **Total Investment**: Total USD amount to invest

3. **Start Trading**
   - Click "Start Grid Trading" to begin
   - Monitor active orders and profits in real-time
   - View grid visualization showing current price and order positions

4. **Stop Trading**
   - Click "Stop Grid Trading" to halt the bot
   - All open orders will be automatically cancelled

## Configuration Example

For ETH trading in a ranging market:

- **Trading Pair**: ETH
- **Lower Price**: 3000
- **Upper Price**: 3500
- **Grid Levels**: 10
- **Total Investment**: 1000

This creates 10 price levels from $3000 to $3500, with approximately $100 invested per level.

## Important Notes

### Security

- **Never share your private key** with anyone
- Use a **dedicated trading wallet**, not your main holdings
- **Test on testnet first** before using mainnet
- Private keys are **stored in memory only** and never saved to disk

### Best Practices

- Grid trading works best in **ranging/sideways markets**
- In strong trending markets, the strategy may underperform
- Start with **small amounts** to test the strategy
- Monitor your positions regularly
- Set appropriate price ranges based on market analysis

### Risk Warning

- Trading cryptocurrencies carries significant risk
- Only invest what you can afford to lose
- Past performance does not guarantee future results
- This bot is provided as-is without warranties

## Technical Details

### Architecture

- **Backend**: Python/Flask REST API (port 8000)
  - Hyperliquid Python SDK integration
  - Grid trading engine with order management
  - Real-time price monitoring

- **Frontend**: React/Vite (port 5000)
  - Interactive configuration interface
  - Live trading dashboard
  - Grid visualization with Recharts

### API Endpoints

- `POST /api/connect` - Connect to Hyperliquid
- `POST /api/start_grid` - Start grid trading
- `POST /api/stop_grid` - Stop grid trading
- `GET /api/status` - Get bot status and stats
- `GET /api/price/<symbol>` - Get current price

## License

MIT License - Use at your own risk

## Support

For issues or questions, please refer to the Hyperliquid documentation or community resources.
