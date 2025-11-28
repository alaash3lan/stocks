import pandas as pd
import numpy as np
import os

def analyze_swdy():
    file_path = "results/latest/history/EGX_SWDY.csv"
    if not os.path.exists(file_path):
        print("SWDY file not found")
        return

    df = pd.read_csv(file_path)
    df['datetime'] = pd.to_datetime(df['datetime'])
    df.set_index('datetime', inplace=True)
    
    weekly = df.resample('W').agg({
        'open': 'first',
        'high': 'max',
        'low': 'min',
        'close': 'last'
    }).dropna()
    
    # 1. Calculate weekly gains
    weekly['gain'] = (weekly['close'] - weekly['open']) / weekly['open']
    
    # 2. Find strong moves (Poles)
    weekly['4w_return'] = weekly['close'].pct_change(4)
    
    print("=== SWDY Weekly Stats ===")
    print(f"Avg Weekly Volatility: {((weekly['high'] - weekly['low']) / weekly['open']).mean():.4f}")
    print(f"Max 4-Week Return: {weekly['4w_return'].max():.4f}")
    
    print("\n=== Potential Poles (>15% in 4 weeks) ===")
    poles = weekly[weekly['4w_return'] > 0.15]
    print(poles[['close', '4w_return']].tail(10))
    
    print("\n=== Recent Price Action (Last 20 Weeks) ===")
    print(weekly[['open', 'high', 'low', 'close']].tail(20))

if __name__ == "__main__":
    analyze_swdy()
