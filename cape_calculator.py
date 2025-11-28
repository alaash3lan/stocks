"""
CAPE (Cyclically Adjusted Price-to-Earnings) Calculator
Simplified 5-year version with estimated inflation adjustment.
"""

import numpy as np
import pandas as pd

class CAPECalculator:
    """Calculate simplified 5-year CAPE ratio."""
    
    EGYPTIAN_INFLATION_RATE = 0.10  # 10% annual average
    TRADING_DAYS_PER_YEAR = 252
    
    @staticmethod
    def calculate_cape(current_price: float, current_eps: float, daily_df: pd.DataFrame, 
                       years: int = 5, inflation_rate: float = None) -> dict:
        """
        Calculate simplified CAPE ratio.
        
        Args:
            current_price: Current stock price
            current_eps: Current EPS (Earnings Per Share)
            daily_df: DataFrame with daily price history (must have 'close' column)
            years: Number of years to average (default 5)
            inflation_rate: Annual inflation rate (default 10% for Egypt)
            
        Returns:
            dict with:
                - cape: CAPE ratio
                - current_pe: Current P/E ratio
                - avg_adjusted_eps: 5-year average inflation-adjusted EPS
                - interpretation: Valuation interpretation
                - years_used: Actual years of data used
        """
        if inflation_rate is None:
            inflation_rate = CAPECalculator.EGYPTIAN_INFLATION_RATE
            
        # Validate inputs
        if current_eps <= 0:
            return {
                'cape': None,
                'current_pe': None,
                'avg_adjusted_eps': None,
                'interpretation': 'N/A (Negative/Zero Earnings)',
                'years_used': 0
            }
            
        if daily_df is None or len(daily_df) < CAPECalculator.TRADING_DAYS_PER_YEAR:
            return {
                'cape': None,
                'current_pe': current_price / current_eps,
                'avg_adjusted_eps': None,
                'interpretation': 'N/A (Insufficient Data)',
                'years_used': 0
            }
        
        # Calculate current P/E
        current_pe = current_price / current_eps
        
        # Get historical annual prices (end of each year)
        bars_per_year = CAPECalculator.TRADING_DAYS_PER_YEAR
        max_years = min(years, len(daily_df) // bars_per_year)
        
        if max_years < 1:
            return {
                'cape': None,
                'current_pe': current_pe,
                'avg_adjusted_eps': None,
                'interpretation': 'N/A (Less than 1 year of data)',
                'years_used': 0
            }
        
        # Sample annual prices (going back from most recent)
        annual_prices = []
        for year_back in range(max_years):
            idx = -(year_back * bars_per_year + 1)  # -1, -253, -505, etc.
            if abs(idx) <= len(daily_df):
                annual_prices.append(daily_df['close'].iloc[idx])
        
        # Estimate historical EPS (assuming P/E was similar to current)
        # This is a simplification: Historical EPS ≈ Historical Price / Current P/E
        historical_eps = [price / current_pe for price in annual_prices]
        
        # Adjust for inflation (bring all to current dollars)
        adjusted_eps = []
        for year_back, eps in enumerate(historical_eps):
            # Inflate to current value: EPS * (1 + inflation)^years_back
            inflation_factor = (1 + inflation_rate) ** year_back
            adjusted_eps.append(eps * inflation_factor)
        
        # Calculate average
        avg_adjusted_eps = np.mean(adjusted_eps)
        
        # Calculate CAPE
        cape = current_price / avg_adjusted_eps
        
        # Interpretation
        if cape < 10:
            interpretation = "Undervalued"
        elif cape < 15:
            interpretation = "Fair Value"
        elif cape < 20:
            interpretation = "Slightly Overvalued"
        elif cape < 30:
            interpretation = "Overvalued"
        else:
            interpretation = "Significantly Overvalued"
        
        return {
            'cape': round(cape, 2),
            'current_pe': round(current_pe, 2),
            'avg_adjusted_eps': round(avg_adjusted_eps, 4),
            'interpretation': interpretation,
            'years_used': max_years
        }
    
    @staticmethod
    def format_cape_report(cape_data: dict) -> str:
        """Format CAPE data for markdown report."""
        if cape_data['cape'] is None:
            return f"**CAPE:** {cape_data['interpretation']}\n**Current P/E:** {cape_data['current_pe']:.2f if cape_data['current_pe'] else 'N/A'}"
        
        return (
            f"**CAPE (5-Year):** {cape_data['cape']:.2f} ({cape_data['interpretation']})\n"
            f"**Current P/E:** {cape_data['current_pe']:.2f}\n"
            f"**Years of Data:** {cape_data['years_used']}\n"
            f"**Avg Adjusted EPS:** {cape_data['avg_adjusted_eps']:.4f}"
        )
