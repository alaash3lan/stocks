import pandas as pd
import numpy as np
import os
import glob

def analyze_stock_characteristics(file_path):
    try:
        df = pd.read_csv(file_path)
        df['datetime'] = pd.to_datetime(df['datetime'])
        df.set_index('datetime', inplace=True)
        
        # Resample to Weekly
        weekly = df.resample('W').agg({
            'open': 'first',
            'high': 'max',
            'low': 'min',
            'close': 'last',
            'volume': 'sum'
        }).dropna()
        
        if len(weekly) < 50:
            return None
            
        # 1. Weekly Volatility (High-Low range %)
        weekly['range_pct'] = (weekly['high'] - weekly['low']) / weekly['open']
        avg_volatility = weekly['range_pct'].mean()
        
        # 2. Trend Strength (Rolling 4-week return)
        weekly['4w_return'] = weekly['close'].pct_change(4)
        strong_moves = weekly[weekly['4w_return'] > 0.15] # Moves > 15% in a month
        avg_strong_move = strong_moves['4w_return'].mean() if not strong_moves.empty else 0
        
        # 3. Pullback Depth (during uptrends)
        # Simple logic: If price > 20-week MA, calculate drops from recent 4-week highs
        weekly['ma20'] = weekly['close'].rolling(20).mean()
        uptrend = weekly[weekly['close'] > weekly['ma20']].copy()
        
        if not uptrend.empty:
            uptrend['recent_high'] = uptrend['high'].rolling(4).max()
            uptrend['pullback'] = (uptrend['recent_high'] - uptrend['low']) / uptrend['recent_high']
            avg_pullback = uptrend['pullback'].mean()
        else:
            avg_pullback = 0
            
        return {
            'symbol': os.path.basename(file_path).replace('.csv', ''),
            'avg_weekly_volatility': avg_volatility,
            'avg_strong_move_4w': avg_strong_move,
            'avg_uptrend_pullback': avg_pullback
        }
        
    except Exception as e:
        return None

def main():
    data_dir = "results/latest/history"
    files = glob.glob(os.path.join(data_dir, "*.csv"))
    
    print(f"Analyzing {len(files)} stocks...")
    
    stats = []
    for f in files:
        res = analyze_stock_characteristics(f)
        if res:
            stats.append(res)
            
    df_stats = pd.DataFrame(stats)
    
    print("\n=== Market Characteristics (Weekly Timeframe) ===")
    print(df_stats.describe())
    
    print("\n=== Top 10 Most Volatile ===")
    print(df_stats.nlargest(10, 'avg_weekly_volatility')[['symbol', 'avg_weekly_volatility']])
    
    print("\n=== Averages for Parameter Tuning ===")
    print(f"Avg Weekly Volatility: {df_stats['avg_weekly_volatility'].mean():.4f}")
    print(f"Avg Strong Move (4W): {df_stats['avg_strong_move_4w'].mean():.4f}")
    print(f"Avg Uptrend Pullback: {df_stats['avg_uptrend_pullback'].mean():.4f}")

if __name__ == "__main__":
    main()
