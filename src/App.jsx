import { useState, useEffect } from 'react'
import axios from 'axios'
import { Play, Square, TrendingUp, DollarSign, Activity, Settings } from 'lucide-react'
import GridChart from './components/GridChart'
import './App.css'

const getApiUrl = () => {
  if (window.location.hostname.includes('replit.dev')) {
    const hostname = window.location.hostname
    const apiHostname = hostname.replace('-5000.', '-8000.')
    return `https://${apiHostname}/api`
  }
  return 'http://localhost:8000/api'
}

const API_URL = getApiUrl()

function App() {
  const [connected, setConnected] = useState(false)
  const [trading, setTrading] = useState(false)
  const [walletAddress, setWalletAddress] = useState('')
  const [privateKey, setPrivateKey] = useState('')
  const [isMainnet, setIsMainnet] = useState(false)
  
  const [symbol, setSymbol] = useState('ETH')
  const [lowerPrice, setLowerPrice] = useState('')
  const [upperPrice, setUpperPrice] = useState('')
  const [gridLevels, setGridLevels] = useState('10')
  const [totalInvestment, setTotalInvestment] = useState('')
  
  const [status, setStatus] = useState(null)
  const [currentPrice, setCurrentPrice] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    checkStatus()
    const interval = setInterval(checkStatus, 3000)
    return () => clearInterval(interval)
  }, [])

  useEffect(() => {
    if (connected && symbol) {
      fetchPrice()
      const interval = setInterval(fetchPrice, 5000)
      return () => clearInterval(interval)
    }
  }, [connected, symbol])

  const checkStatus = async () => {
    try {
      const response = await axios.get(`${API_URL}/status`)
      setStatus(response.data)
      setConnected(response.data.connected)
      setTrading(response.data.trading)
    } catch (err) {
      console.error('Status check failed:', err)
    }
  }

  const fetchPrice = async () => {
    try {
      const response = await axios.get(`${API_URL}/price/${symbol}`)
      setCurrentPrice(response.data.price)
    } catch (err) {
      console.error('Price fetch failed:', err)
    }
  }

  const handleConnect = async () => {
    setError('')
    
    if (!walletAddress || !privateKey) {
      setError('Please enter both wallet address and private key')
      return
    }
    
    if (!walletAddress.startsWith('0x')) {
      setError('Wallet address must start with 0x')
      return
    }
    
    try {
      console.log('Connecting to:', API_URL)
      const response = await axios.post(`${API_URL}/connect`, {
        wallet_address: walletAddress,
        private_key: privateKey,
        is_mainnet: isMainnet
      })
      
      if (response.data.success) {
        setConnected(true)
        setError('')
        alert('Connected successfully!')
      }
    } catch (err) {
      console.error('Connection error:', err)
      const errorMsg = err.response?.data?.error || err.message || 'Connection failed'
      setError(`Connection failed: ${errorMsg}. Please check your credentials and try again.`)
    }
  }

  const handleStartGrid = async () => {
    setError('')
    try {
      const response = await axios.post(`${API_URL}/start_grid`, {
        symbol,
        lower_price: lowerPrice,
        upper_price: upperPrice,
        grid_levels: gridLevels,
        total_investment: totalInvestment
      })
      
      if (response.data.success) {
        setTrading(true)
        alert('Grid trading started!')
      }
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to start grid trading')
    }
  }

  const handleStopGrid = async () => {
    setError('')
    try {
      const response = await axios.post(`${API_URL}/stop_grid`)
      if (response.data.success) {
        setTrading(false)
        alert('Grid trading stopped!')
      }
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to stop grid trading')
    }
  }

  return (
    <div className="app">
      <header className="header">
        <h1><TrendingUp /> Hyperliquid Grid Trading Bot</h1>
        <div className="connection-status">
          <div className={`status-indicator ${connected ? 'connected' : 'disconnected'}`} />
          <span>{connected ? 'Connected' : 'Disconnected'}</span>
        </div>
      </header>

      <div className="container">
        {!connected ? (
          <div className="card">
            <h2><Settings /> Connect to Hyperliquid</h2>
            <div className="form-group">
              <label>Wallet Address</label>
              <input
                type="text"
                value={walletAddress}
                onChange={(e) => setWalletAddress(e.target.value)}
                placeholder="0x..."
              />
            </div>
            <div className="form-group">
              <label>Private Key</label>
              <input
                type="password"
                value={privateKey}
                onChange={(e) => setPrivateKey(e.target.value)}
                placeholder="Enter your private key"
              />
            </div>
            <div className="form-group checkbox-group">
              <label>
                <input
                  type="checkbox"
                  checked={isMainnet}
                  onChange={(e) => setIsMainnet(e.target.checked)}
                />
                Use Mainnet (Testnet by default)
              </label>
            </div>
            <div className="info-box">
              <strong>📝 Need Hyperliquid credentials?</strong>
              <ul>
                <li><strong>Testnet</strong>: Visit <a href="https://app.hyperliquid-testnet.xyz" target="_blank" rel="noopener noreferrer">Hyperliquid Testnet</a> to create a test wallet</li>
                <li><strong>Mainnet</strong>: Use your existing Hyperliquid wallet and private key</li>
                <li>Always test on testnet first before using real funds!</li>
              </ul>
            </div>
            {error && <div className="error">{error}</div>}
            <button className="btn btn-primary" onClick={handleConnect}>
              Connect
            </button>
          </div>
        ) : (
          <>
            <div className="grid-2">
              <div className="card">
                <h2><Settings /> Grid Configuration</h2>
                <div className="form-group">
                  <label>Trading Pair</label>
                  <input
                    type="text"
                    value={symbol}
                    onChange={(e) => setSymbol(e.target.value)}
                    placeholder="ETH"
                    disabled={trading}
                  />
                </div>
                <div className="form-group">
                  <label>Lower Price</label>
                  <input
                    type="number"
                    value={lowerPrice}
                    onChange={(e) => setLowerPrice(e.target.value)}
                    placeholder="e.g., 3000"
                    disabled={trading}
                  />
                </div>
                <div className="form-group">
                  <label>Upper Price</label>
                  <input
                    type="number"
                    value={upperPrice}
                    onChange={(e) => setUpperPrice(e.target.value)}
                    placeholder="e.g., 3500"
                    disabled={trading}
                  />
                </div>
                <div className="form-group">
                  <label>Grid Levels</label>
                  <input
                    type="number"
                    value={gridLevels}
                    onChange={(e) => setGridLevels(e.target.value)}
                    placeholder="e.g., 10"
                    disabled={trading}
                  />
                </div>
                <div className="form-group">
                  <label>Total Investment (USD)</label>
                  <input
                    type="number"
                    value={totalInvestment}
                    onChange={(e) => setTotalInvestment(e.target.value)}
                    placeholder="e.g., 1000"
                    disabled={trading}
                  />
                </div>
                {error && <div className="error">{error}</div>}
                <div className="button-group">
                  {!trading ? (
                    <button className="btn btn-success" onClick={handleStartGrid}>
                      <Play size={18} /> Start Grid Trading
                    </button>
                  ) : (
                    <button className="btn btn-danger" onClick={handleStopGrid}>
                      <Square size={18} /> Stop Grid Trading
                    </button>
                  )}
                </div>
              </div>

              <div className="card">
                <h2><Activity /> Live Status</h2>
                {currentPrice && (
                  <div className="stat-item">
                    <span className="stat-label">Current Price ({symbol})</span>
                    <span className="stat-value">${parseFloat(currentPrice).toFixed(2)}</span>
                  </div>
                )}
                {status?.stats && (
                  <>
                    <div className="stat-item">
                      <span className="stat-label">Total Profit</span>
                      <span className="stat-value profit">
                        <DollarSign size={18} />
                        {status.stats.total_profit}
                      </span>
                    </div>
                    <div className="stat-item">
                      <span className="stat-label">Filled Orders</span>
                      <span className="stat-value">{status.stats.filled_orders_count}</span>
                    </div>
                    <div className="stat-item">
                      <span className="stat-label">Active Orders</span>
                      <span className="stat-value">{status.stats.active_orders_count}</span>
                    </div>
                  </>
                )}
              </div>
            </div>

            {status?.config && (
              <div className="card">
                <h2>Grid Visualization</h2>
                <GridChart 
                  gridPrices={status.config.grid_prices}
                  currentPrice={currentPrice}
                  activeOrders={status.orders || []}
                />
              </div>
            )}

            {status?.orders && status.orders.length > 0 && (
              <div className="card">
                <h2>Active Orders</h2>
                <div className="orders-table">
                  <table>
                    <thead>
                      <tr>
                        <th>Type</th>
                        <th>Price</th>
                        <th>Size</th>
                        <th>Grid Level</th>
                      </tr>
                    </thead>
                    <tbody>
                      {status.orders.map((order, idx) => (
                        <tr key={idx}>
                          <td>
                            <span className={`badge ${order.type}`}>
                              {order.type.toUpperCase()}
                            </span>
                          </td>
                          <td>${order.price.toFixed(2)}</td>
                          <td>{order.size.toFixed(4)}</td>
                          <td>${order.grid_level.toFixed(2)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}

export default App
