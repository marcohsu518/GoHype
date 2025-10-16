import pandas as pd
import numpy as np
from typing import Dict, List, Tuple

class VolatilityAnalyzer:
    """
    Analyzes historical price data to calculate volatility and recommend
    optimal grid trading parameters based on statistical probability.
    """
    
    def __init__(self, candles: List[Dict]):
        """
        Initialize with historical candle data from Hyperliquid.
        
        Args:
            candles: List of candle dicts with keys: t, T, o, h, l, c, v
        """
        self.candles = candles
        self.df = self._prepare_dataframe()
    
    def _prepare_dataframe(self) -> pd.DataFrame:
        """Convert candle data to pandas DataFrame for analysis."""
        if not self.candles:
            return pd.DataFrame()
        
        df = pd.DataFrame(self.candles)
        
        # Convert string prices to float
        df['open'] = df['o'].astype(float)
        df['high'] = df['h'].astype(float)
        df['low'] = df['l'].astype(float)
        df['close'] = df['c'].astype(float)
        df['volume'] = df['v'].astype(float)
        
        # Convert timestamps to datetime
        df['timestamp'] = pd.to_datetime(df['t'], unit='ms')
        df = df.sort_values('timestamp')
        
        return df
    
    def calculate_volatility(self) -> float:
        """
        Calculate volatility using standard deviation of log returns.
        This is the industry-standard measure of price fluctuation.
        
        Returns:
            Daily volatility (standard deviation of log returns)
        """
        if len(self.df) < 2:
            return 0.0
        
        # Calculate log returns: ln(P_t / P_{t-1})
        self.df['log_returns'] = np.log(self.df['close'] / self.df['close'].shift(1))
        
        # Calculate standard deviation of returns (volatility)
        volatility = self.df['log_returns'].std()
        
        return volatility
    
    def calculate_price_statistics(self) -> Dict[str, float]:
        """
        Calculate comprehensive price statistics for the period.
        
        Returns:
            Dictionary with mean, median, std, min, max prices
        """
        if self.df.empty:
            return {}
        
        return {
            'mean': float(self.df['close'].mean()),
            'median': float(self.df['close'].median()),
            'std': float(self.df['close'].std()),
            'min': float(self.df['close'].min()),
            'max': float(self.df['close'].max()),
            'current': float(self.df['close'].iloc[-1])
        }
    
    def recommend_grid_parameters(
        self, 
        k_factor: float = 1.5,
        min_grid_spacing_percent: float = 0.005,
        target_profit_per_trade: float = 0.01
    ) -> Dict:
        """
        Recommend optimal grid parameters based on volatility analysis.
        
        Args:
            k_factor: Volatility multiplier for range (2.0 = ±2 standard deviations)
            min_grid_spacing_percent: Minimum spacing between grids (0.005 = 0.5%)
            target_profit_per_trade: Target profit per grid level (0.01 = 1%)
        
        Returns:
            Dictionary with recommended grid parameters
        """
        if self.df.empty:
            return {
                'error': 'Insufficient historical data'
            }
        
        volatility = self.calculate_volatility()
        stats = self.calculate_price_statistics()
        current_price = stats['current']
        
        # Calculate price range based on volatility
        vol_price_range = k_factor * volatility * current_price
        
        # Define upper and lower bounds
        upper_bound = current_price + vol_price_range
        lower_bound = current_price - vol_price_range
        total_range = upper_bound - lower_bound
        
        # Calculate grid spacing based on target profit
        grid_spacing_absolute = current_price * target_profit_per_trade
        
        # Ensure minimum spacing
        min_spacing = current_price * min_grid_spacing_percent
        grid_spacing_absolute = max(grid_spacing_absolute, min_spacing)
        
        # Calculate optimal number of grids based on desired spacing
        num_grids = int(total_range / grid_spacing_absolute)
        
        # CRITICAL: Handle extremely narrow volatility ranges
        # If range can't support even 2 grids at minimum spacing, widen the range
        min_grids_for_grid_trading = 2
        min_range_for_grid_trading = min_grids_for_grid_trading * grid_spacing_absolute
        
        if total_range < min_range_for_grid_trading:
            # Volatility too low - widen bounds to accommodate minimum 2 grids at target spacing
            # This ensures we maintain minimum spacing constraint
            total_range = min_range_for_grid_trading
            upper_bound = current_price + (total_range / 2)
            lower_bound = current_price - (total_range / 2)
            num_grids = min_grids_for_grid_trading
            actual_spacing = grid_spacing_absolute
        elif num_grids < 3:
            # Range supports <3 grids at minimum spacing
            # Use exactly what the range supports (2 grids minimum)
            num_grids = max(min_grids_for_grid_trading, num_grids)
            actual_spacing = total_range / num_grids
        else:
            # Normal case: range supports 3+ grids
            # Cap at reasonable maximum (50 grids)
            num_grids = min(num_grids, 50)
            actual_spacing = total_range / num_grids
        
        actual_spacing_percent = (actual_spacing / current_price) * 100
        
        # Calculate probability of price touching bounds (assumes normal distribution)
        # For k=1.5 (default), ~87% probability; k=2, ~95%; k=1, ~68%
        touch_probability = self._calculate_touch_probability(k_factor)
        
        return {
            'symbol': self.candles[0].get('s', 'Unknown'),
            'current_price': round(current_price, 6),
            'volatility': round(volatility, 6),
            'volatility_percent': round(volatility * 100, 2),
            'k_factor': k_factor,
            'upper_bound': round(upper_bound, 6),
            'lower_bound': round(lower_bound, 6),
            'recommended_grids': num_grids,
            'grid_spacing_absolute': round(actual_spacing, 6),
            'grid_spacing_percent': round(actual_spacing_percent, 2),
            'target_profit_per_trade': round(target_profit_per_trade * 100, 2),
            'touch_probability': round(touch_probability * 100, 1),
            'data_points': len(self.df),
            'price_stats': {
                'mean': round(stats['mean'], 2),
                'min': round(stats['min'], 2),
                'max': round(stats['max'], 2)
            }
        }
    
    def _calculate_touch_probability(self, k_factor: float) -> float:
        """
        Calculate probability that price will touch the bounds.
        Based on normal distribution and empirical rule.
        
        Args:
            k_factor: Number of standard deviations
        
        Returns:
            Probability (0-1) that price touches bounds
        """
        from scipy import stats
        
        try:
            # For normal distribution, calculate cumulative probability
            # P(|X| <= k*σ) = 2*Φ(k) - 1, where Φ is CDF
            prob_within = 2 * stats.norm.cdf(k_factor) - 1
            # Touch probability is complement
            prob_touch = 1 - prob_within
            return prob_touch
        except:
            # Fallback to empirical rule approximations
            if k_factor >= 3:
                return 0.997  # 99.7% for 3-sigma
            elif k_factor >= 2:
                return 0.95   # 95% for 2-sigma
            elif k_factor >= 1.5:
                return 0.87   # ~87% for 1.5-sigma
            elif k_factor >= 1:
                return 0.68   # 68% for 1-sigma
            else:
                return 0.50   # Conservative estimate
    
    def get_volatility_report(self) -> Dict:
        """
        Generate a comprehensive volatility analysis report.
        
        Returns:
            Detailed report with multiple k-factor scenarios
        """
        if self.df.empty:
            return {'error': 'No data available'}
        
        volatility = self.calculate_volatility()
        stats = self.calculate_price_statistics()
        
        # Generate recommendations for different risk levels
        scenarios = {
            'conservative': self.recommend_grid_parameters(k_factor=1.0, target_profit_per_trade=0.015),
            'moderate': self.recommend_grid_parameters(k_factor=1.5, target_profit_per_trade=0.01),
            'aggressive': self.recommend_grid_parameters(k_factor=2.0, target_profit_per_trade=0.008)
        }
        
        return {
            'volatility': round(volatility, 6),
            'volatility_percent': round(volatility * 100, 2),
            'price_stats': stats,
            'scenarios': scenarios,
            'data_quality': {
                'candles_analyzed': len(self.df),
                'time_range_days': (self.df['timestamp'].max() - self.df['timestamp'].min()).days,
                'has_gaps': self._detect_data_gaps()
            }
        }
    
    def _detect_data_gaps(self) -> bool:
        """Check if there are significant gaps in the data."""
        if len(self.df) < 2:
            return True
        
        # Calculate time differences between candles
        time_diffs = self.df['timestamp'].diff()
        median_diff = time_diffs.median()
        
        # If any gap is more than 3x the median, flag it
        max_gap = time_diffs.max()
        return max_gap > median_diff * 3
