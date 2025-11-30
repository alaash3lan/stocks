import argparse
import pandas as pd
from tvDatafeed import TvDatafeed, Interval
from classical_patterns import PatternRecognizer
import os

def run_test(symbol, test_date):
    print(f"\n🚀 Simulating Analysis for {symbol} on {test_date}")
    print("=" * 60)
    
    # Ensure symbol format
    if ":" not in symbol:
        symbol = f"EGX:{symbol}"
    exchange, ticker = symbol.split(':')
    
    tv = TvDatafeed()
    
    # Fetch enough history (approx 2 years back from today to ensure we cover the test date)
    print("📥 Fetching historical data...")
    try:
        df = tv.get_hist(symbol=ticker, exchange=exchange, interval=Interval.in_daily, n_bars=1000)
    except Exception as e:
        print(f"❌ Error fetching data: {e}")
        return

    if df is None or df.empty:
        print("❌ No data found.")
        return
        
    # Use Unified Data Processor
    from data_processor import DataProcessor
    weekly_df = DataProcessor.prepare_weekly_data(df, end_date=test_date)
    
    if weekly_df is None:
        print("❌ Insufficient data for analysis (Weekly).")
        return

    # Analyze
    print("🔍 Analyzing patterns...")
    recognizer = PatternRecognizer(weekly_df)
    patterns = recognizer.analyze_all()
    
    # Filter for FRESH breakouts
    valid_patterns = []
    if patterns:
        for p in patterns:
            if p['breakout']:
                valid_patterns.append(p)
    
    print("\n📊 RESULTS:")
    print("-" * 30)
    
    if valid_patterns:
        print(f"✅ SIGNAL DETECTED!")
        for p in valid_patterns:
            print(f"   🔹 Pattern: {p['pattern']}")
            print(f"   🔹 Target:  {p['target']:.2f}")
            print(f"   🔹 Stop:    {p['stop']:.2f}")
            print(f"   🔹 Price:   {weekly_df['close'].iloc[-1]:.2f}")
    else:
        print("⚪ NEUTRAL (No clear fresh patterns)")

    # Check Future Performance (if possible)
    future_df = df.loc[df.index > test_date]
    if not future_df.empty:
        print("\n🔮 FUTURE PERFORMANCE (Next 8 Weeks):")
        print("-" * 30)
        entry = weekly_df['close'].iloc[-1]
        horizon = future_df.iloc[:40] # Approx 8 weeks
        max_price = horizon['high'].max()
        max_gain = ((max_price - entry) / entry) * 100
        print(f"   🚀 Max Price Reached: {max_price:.2f}")
        print(f"   📈 Max Potential Gain: {max_gain:.1f}%")
    else:
        print("\n🔮 FUTURE PERFORMANCE: Unknown (No future data available)")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Test stock analysis at a specific historical date.')
    parser.add_argument('--single', type=str, required=True, help='Stock symbol (e.g., NIPH)')
    parser.add_argument('--date', type=str, required=True, help='Date to simulate (YYYY-MM-DD)')
    
    args = parser.parse_args()
    run_test(args.single, args.date)
