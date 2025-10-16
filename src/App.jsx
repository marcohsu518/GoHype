import { useState, useEffect } from 'react'
import axios from 'axios'
import { Play, Square, TrendingUp, DollarSign, Activity, Settings } from 'lucide-react'
import GridChart from './components/GridChart'
import './App.css'

// Use relative path for API calls - Vite will proxy to backend
const API_URL = '/api'
console.log('API_URL:', API_URL)

function App() {
  const [connected, setConnected] = useState(false)
  const [trading, setTrading] = useState(false)
  const [walletAddress, setWalletAddress] = useState('')
  const [privateKey, setPrivateKey] = useState('')
  const [isMainnet, setIsMainnet] = useState(true)
  
  const [symbol, setSymbol] = useState('')
  const [lowerPrice, setLowerPrice] = useState('')
  const [upperPrice, setUpperPrice] = useState('')
  const [gridLevels, setGridLevels] = useState('10')
  const [investmentPercentage, setInvestmentPercentage] = useState(50)
  
  const [status, setStatus] = useState(null)
  const [currentPrice, setCurrentPrice] = useState(null)
  const [walletBalance, setWalletBalance] = useState(null)
  const [loadingBalance, setLoadingBalance] = useState(false)
  const [balanceError, setBalanceError] = useState('')
  const [error, setError] = useState('')
  const [spotPairs, setSpotPairs] = useState([])
  const [loadingPairs, setLoadingPairs] = useState(false)
  const [volatilityData, setVolatilityData] = useState(null)
  const [loadingVolatility, setLoadingVolatility] = useState(false)
  const [showVolatilityPanel, setShowVolatilityPanel] = useState(false)
  
  // Volatility analysis configuration
  const [lookbackDays, setLookbackDays] = useState(90)
  const [timeframe, setTimeframe] = useState('1d')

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
  
  const fetchSpotPairs = async () => {
    setLoadingPairs(true)
    setError('')
    try {
      const response = await axios.get(`${API_URL}/spot-pairs`)
      if (response.data.success) {
        setSpotPairs(response.data.pairs)
        // Set default symbol to first pair's base token if available
        if (response.data.pairs.length > 0 && !symbol) {
          setSymbol(response.data.pairs[0].base)
        }
        
        // Check if we got an empty list despite success
        if (response.data.pairs.length === 0) {
          setError('No trading pairs available. This may be a connection issue.')
        }
      }
    } catch (err) {
      console.error('Failed to fetch spot pairs:', err)
      const errorMsg = err.response?.data?.error || 'Failed to load trading pairs from Hyperliquid'
      setError(errorMsg)
      // DON'T clear the existing pairs on error - keep them so the UI doesn't break
      // setSpotPairs([])
    } finally {
      setLoadingPairs(false)
    }
  }
  
  const fetchBalance = async () => {
    setLoadingBalance(true)
    setBalanceError('')
    try {
      const response = await axios.get(`${API_URL}/balance`)
      if (response.data.success) {
        setWalletBalance(response.data.balance)
        setBalanceError('')
      }
    } catch (err) {
      console.error('Failed to fetch balance:', err)
      const errorMsg = err.response?.data?.error || 'Failed to load wallet balance'
      setBalanceError(errorMsg)
      setWalletBalance(null)
    } finally {
      setLoadingBalance(false)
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
        // Fetch balance and spot pairs after successful connection
        fetchBalance()
        fetchSpotPairs()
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
    
    if (walletBalance === null) {
      setError('Unable to determine wallet balance. Please reconnect.')
      return
    }
    
    if (walletBalance === 0) {
      setError('Wallet balance is zero. Please add funds to your account.')
      return
    }
    
    const totalInvestment = (walletBalance * investmentPercentage) / 100
    
    if (totalInvestment === 0) {
      setError('Investment amount cannot be zero')
      return
    }
    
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

  const fetchVolatilityAnalysis = async () => {
    if (!symbol) {
      setError('Please select a trading pair first')
      return
    }
    
    setLoadingVolatility(true)
    setError('')
    
    try {
      const response = await axios.post(`${API_URL}/volatility-analysis`, {
        symbol: symbol,
        lookback_days: lookbackDays,
        interval: timeframe,
        k_factor: 1.5,
        target_profit: 1.0
      })
      
      if (response.data.success) {
        setVolatilityData(response.data)
        // Auto-fill grid parameters with recommendations
        const rec = response.data.recommendations
        setLowerPrice(rec.lower_bound.toString())
        setUpperPrice(rec.upper_bound.toString())
        setGridLevels(rec.recommended_grids.toString())
      }
    } catch (err) {
      console.error('Volatility analysis failed:', err)
      setError(err.response?.data?.error || 'Failed to analyze volatility')
    } finally {
      setLoadingVolatility(false)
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
                Use Mainnet (default)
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
                  <label>Trading Pair (Spot)</label>
                  {loadingPairs ? (
                    <div className="loading-text">Loading pairs...</div>
                  ) : spotPairs.length === 0 ? (
                    <div>
                      <div className="error-text">No trading pairs loaded</div>
                      <button 
                        className="btn btn-secondary" 
                        onClick={fetchSpotPairs}
                        style={{marginTop: '10px'}}
                      >
                        Retry Loading Pairs
                      </button>
                    </div>
                  ) : (
                    <>
                      <select
                        value={symbol}
                        onChange={(e) => setSymbol(e.target.value)}
                        disabled={trading}
                        className="select-input"
                      >
                        <option value="">Select a trading pair</option>
                        {spotPairs.map((pair, index) => (
                          <option key={index} value={pair.base}>
                            {pair.display} - {pair.base}
                          </option>
                        ))}
                      </select>
                      <small className="help-text">
                        {spotPairs.length} spot pairs available
                      </small>
                    </>
                  )}
                </div>
                
                <div className="form-group">
                  <label>📈 Volatility Analysis Settings</label>
                  <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px', marginBottom: '10px'}}>
                    <div>
                      <label style={{fontSize: '0.9rem', color: '#888'}}>Lookback Period (days)</label>
                      <input
                        type="number"
                        value={lookbackDays}
                        onChange={(e) => setLookbackDays(parseInt(e.target.value) || 90)}
                        min="7"
                        max="365"
                        disabled={trading}
                        className="input-field"
                        placeholder="90"
                      />
                    </div>
                    <div>
                      <label style={{fontSize: '0.9rem', color: '#888'}}>Timeframe</label>
                      <select
                        value={timeframe}
                        onChange={(e) => setTimeframe(e.target.value)}
                        disabled={trading}
                        className="select-input"
                      >
                        <option value="1m">1 Minute</option>
                        <option value="5m">5 Minutes</option>
                        <option value="15m">15 Minutes</option>
                        <option value="30m">30 Minutes</option>
                        <option value="1h">1 Hour</option>
                        <option value="4h">4 Hours</option>
                        <option value="1d">1 Day</option>
                        <option value="1w">1 Week</option>
                      </select>
                    </div>
                  </div>
                  <small className="help-text" style={{display: 'block', marginBottom: '10px'}}>
                    Configure historical data for volatility calculation
                  </small>
                </div>
                
                <div className="form-group">
                  <button 
                    className="btn btn-secondary"
                    onClick={fetchVolatilityAnalysis}
                    disabled={!symbol || loadingVolatility || trading}
                    style={{width: '100%', marginBottom: '15px'}}
                  >
                    {loadingVolatility ? '🔄 Analyzing...' : '🎯 Auto-Configure with Volatility Analysis'}
                  </button>
                  {volatilityData && (
                    <div className="volatility-panel">
                      <h4>📊 Volatility Analysis Results</h4>
                      <div className="volatility-stats">
                        <div className="stat-row">
                          <span>Current Price:</span>
                          <strong>${volatilityData.recommendations.current_price}</strong>
                        </div>
                        <div className="stat-row">
                          <span>Daily Volatility:</span>
                          <strong>{volatilityData.recommendations.volatility_percent}%</strong>
                        </div>
                        <div className="stat-row">
                          <span>Recommended Range:</span>
                          <strong>${volatilityData.recommendations.lower_bound} - ${volatilityData.recommendations.upper_bound}</strong>
                        </div>
                        <div className="stat-row">
                          <span>Grid Levels:</span>
                          <strong>{volatilityData.recommendations.recommended_grids}</strong>
                        </div>
                        <div className="stat-row">
                          <span>Grid Spacing:</span>
                          <strong>{volatilityData.recommendations.grid_spacing_percent}%</strong>
                        </div>
                        <div className="stat-row">
                          <span>Touch Probability:</span>
                          <strong>{volatilityData.recommendations.touch_probability}%</strong>
                        </div>
                      </div>
                      <small className="help-text">
                        Based on {volatilityData.recommendations.data_points} days of historical data ({volatilityData.config?.timeframe || volatilityData.config?.interval || '1d'} candles, {volatilityData.config?.lookback_days || 90} day lookback)
                      </small>
                    </div>
                  )}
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
                  <label>
                    Investment Amount
                    {walletBalance !== null && !loadingBalance && (
                      <span className="balance-info">
                        (Wallet: ${parseFloat(walletBalance).toFixed(2)})
                      </span>
                    )}
                  </label>
                  <div className="slider-container">
                    <input
                      type="range"
                      min="1"
                      max="100"
                      value={investmentPercentage}
                      onChange={(e) => setInvestmentPercentage(parseInt(e.target.value))}
                      disabled={trading || loadingBalance || walletBalance === null}
                      className="investment-slider"
                    />
                    <div className="slider-labels">
                      <span>{investmentPercentage}% of balance</span>
                      {walletBalance !== null && !loadingBalance && (
                        <span className="investment-amount">
                          ${((walletBalance * investmentPercentage) / 100).toFixed(2)}
                        </span>
                      )}
                    </div>
                  </div>
                  {loadingBalance && (
                    <small className="help-text">Loading wallet balance...</small>
                  )}
                  {balanceError && (
                    <div className="error-text" style={{marginTop: '8px'}}>
                      {balanceError}
                      <button 
                        className="btn btn-secondary" 
                        onClick={fetchBalance}
                        style={{marginTop: '8px', padding: '6px 12px', fontSize: '12px'}}
                      >
                        Retry
                      </button>
                    </div>
                  )}
                  {walletBalance === 0 && !loadingBalance && !balanceError && (
                    <small className="help-text" style={{color: '#dc2626'}}>
                      Wallet balance is zero. Please add funds to your account.
                    </small>
                  )}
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
