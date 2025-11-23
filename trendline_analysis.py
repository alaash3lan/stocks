import numpy as np
from scipy.stats import linregress

class TrendlineAnalyzer:
    def __init__(self, df):
        self.df = df
        self.closes = df['close'].values
        self.highs = df['high'].values
        self.lows = df['low'].values
        self.dates = df.index

    def find_trendline(self, trend_type='support'):
        """
        Finds the best fit trendline connecting swing points.
        Rule of 4: Needs at least 3 touches, break on 4th.
        """
        # Get swing points
        if trend_type == 'support':
            points = self.get_swing_lows()
            prices = self.lows
        else:
            points = self.get_swing_highs()
            prices = self.highs
            
        if len(points) < 3: return None
        
        # Try to fit a line through the last 3-4 major points
        # This is a simplified linear regression approach
        # In reality, Brandt draws lines connecting extreme wicks
        
        x = points[-4:] # Last 4 swing points
        y = prices[x]
        
        slope, intercept, r_value, p_value, std_err = linregress(x, y)
        
        # Check fit quality
        if r_value**2 < 0.9: return None # Not a clean line
        
        # Check current price relative to line
        current_idx = len(self.df) - 1
        line_price = slope * current_idx + intercept
        current_price = self.closes[-1]
        
        # Breakout detection
        if trend_type == 'resistance' and current_price > line_price * 1.01:
            return {
                'type': 'Downtrend Breakout',
                'touches': len(x),
                'slope': slope,
                'breakout_price': current_price,
                'line_price': line_price
            }
            
        if trend_type == 'support' and current_price < line_price * 0.99:
             return {
                'type': 'Uptrend Breakdown',
                'touches': len(x),
                'slope': slope,
                'breakout_price': current_price,
                'line_price': line_price
            }
            
        return None

    def get_swing_lows(self, order=5):
        from scipy.signal import argrelextrema
        return argrelextrema(self.lows, np.less, order=order)[0]

    def get_swing_highs(self, order=5):
        from scipy.signal import argrelextrema
        return argrelextrema(self.highs, np.greater, order=order)[0]
