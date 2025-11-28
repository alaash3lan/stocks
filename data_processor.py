import pandas as pd

class DataProcessor:
    @staticmethod
    def prepare_weekly_data(daily_df, end_date=None):
        """
        Converts daily dataframe to weekly timeframe consistently.
        
        Args:
            daily_df (pd.DataFrame): DataFrame with daily OHLCV data.
            end_date (str or datetime, optional): Cut-off date for simulation.
            
        Returns:
            pd.DataFrame: Weekly resampled dataframe ready for analysis.
        """
        if daily_df is None or daily_df.empty:
            return None
            
        # Ensure index is datetime
        if not isinstance(daily_df.index, pd.DatetimeIndex):
            daily_df.index = pd.to_datetime(daily_df.index)
            
        # Filter by date if provided (Simulation Mode)
        if end_date:
            daily_df = daily_df[daily_df.index <= pd.Timestamp(end_date)]
            
        if len(daily_df) < 50: # Minimum daily bars required
            return None
            
        # Resample to Weekly (Ending on Sunday/Thursday depending on market, but 'W' defaults to Sunday)
        # Logic: Open=First, High=Max, Low=Min, Close=Last, Volume=Sum
        weekly_df = daily_df.resample('W').agg({
            'open': 'first',
            'high': 'max',
            'low': 'min',
            'close': 'last',
            'volume': 'sum'
        }).dropna()
        
        # Filter out incomplete weeks if they have very little data (optional, but keeps noise out)
        # For now, we keep them as "developing candles" which is realistic
        
        if len(weekly_df) < 20: # Minimum weekly bars required for patterns
            return None
            
        return weekly_df
