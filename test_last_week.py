import pandas as pd
from tvDatafeed import TvDatafeed, Interval
from classical_patterns import PatternRecognizer
from trendline_analysis import TrendlineAnalyzer
import datetime

# Configuration
TEST_DATE = "2025-11-16"
STOCKS = ['EGX:ISPH']

def run_test():
    print(f"🚀 Running Simulation for Date: {TEST_DATE}")
    print("=" * 50)
    
    tv = TvDatafeed()
    
    for symbol in STOCKS:
        print(f"Analyzing {symbol}...", end=" ")
        try:
            exchange, ticker = symbol.split(':')
            # Fetch enough data to cover history up to test date
            df = tv.get_hist(symbol=ticker, exchange=exchange, interval=Interval.in_daily, n_bars=600)
            
            if df is None or df.empty:
                print("❌ No Data")
                continue
                
            # Slice data up to TEST_DATE
            mask = df.index <= TEST_DATE
            past_df = df.loc[mask]
            
            if len(past_df) < 100:
                print("❌ Insufficient History")
                continue
                
            # Resample to Weekly (Brandt's Rule)
            weekly_df = past_df.resample('W').agg({
                'open': 'first',
                'high': 'max',
                'low': 'min',
                'close': 'last',
                'volume': 'sum'
            }).dropna()
            
            if len(weekly_df) < 20:
                print("❌ Insufficient Weekly Data")
                continue

            # Analyze
            recognizer = PatternRecognizer(weekly_df)
            patterns = recognizer.analyze_all()
            
            # Filter for FRESH breakouts only (logic we just added)
            valid_patterns = []
            if patterns:
                for p in patterns:
                    if p['breakout']:
                        valid_patterns.append(p)
            
            if valid_patterns:
                print("✅ SIGNAL FOUND!")
                for p in valid_patterns:
                    print(f"   - Pattern: {p['pattern']}")
                    print(f"   - Target: {p['target']:.2f}")
                    print(f"   - Stop: {p['stop']:.2f}")
            else:
                print("⚪ Neutral")
                
        except Exception as e:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    run_test()
