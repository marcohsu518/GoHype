import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ReferenceLine, ResponsiveContainer } from 'recharts'

function GridChart({ gridPrices, currentPrice, activeOrders }) {
  const chartData = gridPrices.map((price, index) => ({
    level: index + 1,
    price: price,
    gridPrice: price
  }))

  const buyOrders = activeOrders.filter(o => o.type === 'buy')
  const sellOrders = activeOrders.filter(o => o.type === 'sell')

  return (
    <div style={{ width: '100%', height: 400 }}>
      <ResponsiveContainer>
        <LineChart data={chartData} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis 
            dataKey="level" 
            label={{ value: 'Grid Level', position: 'insideBottom', offset: -5 }}
          />
          <YAxis 
            label={{ value: 'Price (USD)', angle: -90, position: 'insideLeft' }}
            domain={['dataMin - 50', 'dataMax + 50']}
          />
          <Tooltip 
            formatter={(value) => `$${value.toFixed(2)}`}
            labelFormatter={(label) => `Level ${label}`}
          />
          <Legend />
          <Line 
            type="monotone" 
            dataKey="gridPrice" 
            stroke="#667eea" 
            strokeWidth={2}
            name="Grid Levels"
            dot={{ fill: '#667eea', r: 4 }}
          />
          {currentPrice && (
            <ReferenceLine 
              y={currentPrice} 
              stroke="#10b981" 
              strokeWidth={2}
              strokeDasharray="5 5"
              label={{ value: 'Current Price', position: 'right', fill: '#10b981' }}
            />
          )}
          {buyOrders.map((order, idx) => (
            <ReferenceLine 
              key={`buy-${idx}`}
              y={order.price} 
              stroke="#3b82f6" 
              strokeDasharray="3 3"
            />
          ))}
          {sellOrders.map((order, idx) => (
            <ReferenceLine 
              key={`sell-${idx}`}
              y={order.price} 
              stroke="#ef4444" 
              strokeDasharray="3 3"
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
      <div style={{ marginTop: 20, display: 'flex', gap: 20, justifyContent: 'center', fontSize: 14 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <div style={{ width: 20, height: 3, background: '#667eea' }} />
          <span>Grid Levels</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <div style={{ width: 20, height: 3, background: '#10b981', borderStyle: 'dashed' }} />
          <span>Current Price</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <div style={{ width: 20, height: 3, background: '#3b82f6', borderStyle: 'dashed' }} />
          <span>Buy Orders</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <div style={{ width: 20, height: 3, background: '#ef4444', borderStyle: 'dashed' }} />
          <span>Sell Orders</span>
        </div>
      </div>
    </div>
  )
}

export default GridChart
