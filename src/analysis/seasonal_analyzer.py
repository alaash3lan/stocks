import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional
from datetime import datetime

class SeasonalAnalyzer:
    """
    Analyzes historical price data to identify seasonal patterns and cycles.
    """

    def __init__(self, daily_df: pd.DataFrame):
        self.df = daily_df.copy()
        # Ensure index is datetime
        if not isinstance(self.df.index, pd.DatetimeIndex):
            self.df.index = pd.to_datetime(self.df.index)
        
        self.df = self.df.sort_index()

    def analyze(self) -> Dict[str, Any]:
        """Run full seasonal analysis."""
        if len(self.df) < 252:  # Need at least 1 year of data
            return None

        return {
            "monthly_patterns": self.calculate_monthly_patterns(),
            "quarterly_performance": self.calculate_quarterly_performance(),
            "cycles": self.detect_cycles(),
            "forecast": self.generate_forecast()
        }

    def calculate_monthly_patterns(self) -> Dict[str, Any]:
        """Calculate average return for each month."""
        df = self.df.copy()
        df['month'] = df.index.month
        df['pct_change'] = df['close'].pct_change() * 100

        monthly_stats = df.groupby('month')['pct_change'].agg(['mean', 'count', 'std'])
        
        # Map month numbers to names
        month_names = {
            1: 'Jan', 2: 'Feb', 3: 'Mar', 4: 'Apr', 5: 'May', 6: 'Jun',
            7: 'Jul', 8: 'Aug', 9: 'Sep', 10: 'Oct', 11: 'Nov', 12: 'Dec'
        }
        
        patterns = {}
        for month in range(1, 13):
            if month in monthly_stats.index:
                patterns[month_names[month]] = {
                    'avg_return': monthly_stats.loc[month, 'mean'],
                    'consistency': 1.0 / (monthly_stats.loc[month, 'std'] + 0.001) # Simple consistency metric
                }
            else:
                patterns[month_names[month]] = {'avg_return': 0.0, 'consistency': 0.0}

        # Identify best and worst
        sorted_months = sorted(patterns.items(), key=lambda x: x[1]['avg_return'], reverse=True)
        best_months = [m[0] for m in sorted_months[:3]]
        worst_months = [m[0] for m in sorted_months[-3:]]

        current_month = datetime.now().month
        current_month_name = month_names[current_month]

        return {
            'monthly_data': patterns,
            'best_months': best_months,
            'worst_months': worst_months,
            'current_month': current_month_name,
            'current_month_avg': patterns[current_month_name]['avg_return']
        }

    def calculate_quarterly_performance(self) -> Dict[str, float]:
        """Calculate average performance by quarter."""
        df = self.df.copy()
        df['quarter'] = df.index.quarter
        df['pct_change'] = df['close'].pct_change() * 100
        
        q_stats = df.groupby('quarter')['pct_change'].mean()
        
        return {
            'Q1': q_stats.get(1, 0.0),
            'Q2': q_stats.get(2, 0.0),
            'Q3': q_stats.get(3, 0.0),
            'Q4': q_stats.get(4, 0.0),
            'current_quarter': f"Q{datetime.now().month // 3 + 1}" # Approx
        }

    def detect_cycles(self) -> Dict[str, Any]:
        """Detect dominant price cycles using autocorrelation."""
        # Calculate daily returns
        returns = self.df['close'].pct_change().dropna()
        
        # Check autocorrelation for various lags
        # We look for cycles between 20 days (1 month) and 252 days (1 year)
        correlations = []
        for lag in range(20, 260, 5):
            if len(returns) > lag + 50:
                corr = returns.autocorr(lag)
                correlations.append((lag, corr))
        
        if not correlations:
            return {'dominant_cycle_days': 0, 'strength': 0, 'position': 'Unknown'}

        # Find strongest positive correlation
        best_cycle = max(correlations, key=lambda x: x[1])
        cycle_days = best_cycle[0]
        strength = best_cycle[1]

        # Determine current position in cycle (simplified)
        # Look at the last 'cycle_days' period
        last_period = self.df['close'].iloc[-cycle_days:]
        
        # Normalize to 0-1
        min_p = last_period.min()
        max_p = last_period.max()
        current_p = last_period.iloc[-1]
        
        if max_p - min_p == 0:
            position_pct = 0.5
        else:
            position_pct = (current_p - min_p) / (max_p - min_p)
            
        position_desc = "Bottoming" if position_pct < 0.2 else \
                        "Rising" if position_pct < 0.8 else \
                        "Peaking"

        return {
            'dominant_cycle_days': cycle_days,
            'strength': strength,
            'current_position_pct': position_pct,
            'position_description': position_desc
        }

    def generate_forecast(self) -> str:
        """Generate a text forecast based on seasonal data."""
        patterns = self.calculate_monthly_patterns()
        current_month = patterns['current_month']
        avg_return = patterns['current_month_avg']
        
        trend = "positive" if avg_return > 0 else "negative"
        strength = "strong" if abs(avg_return) > 3 else "moderate" if abs(avg_return) > 1 else "weak"
        
        return f"Based on historical patterns, {current_month} typically shows {strength} {trend} performance ({avg_return:+.1f}% avg)."
