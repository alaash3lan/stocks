import pandas as pd
from tvDatafeed import TvDatafeed, Interval
from classical_patterns import PatternRecognizer
from data_processor import DataProcessor

# Fetch ACAMD data
tv = TvDatafeed()
df = tv.get_hist(symbol="ACAMD", exchange="EGX", interval=Interval.in_daily, n_bars=200)

if df is not None and not df.empty:
    # Convert to weekly
    weekly_df = DataProcessor.prepare_weekly_data(df)
    
    if weekly_df is not None and len(weekly_df) > 60:
        print(f"📊 Total weekly bars: {len(weekly_df)}")
        print(f"📅 Date range: {weekly_df.index[0]} to {weekly_df.index[-1]}")
        
        # Test at the breakout point (around Nov 17-25)
        # Find the index closest to Nov 17
        nov_17_idx = weekly_df.index.get_loc('2025-11-17', method='nearest')
        print(f"\n🎯 Testing at index {nov_17_idx} (around Nov 17)")
        
        # Simulate being at that point
        test_df = weekly_df.iloc[:nov_17_idx+1]
        
        recognizer = PatternRecognizer(test_df)
        
        # Check accumulation
        acc_window = test_df.iloc[-50:-5]
        acc_high = acc_window['high'].max()
        acc_low = acc_window['low'].min()
        acc_range = (acc_high - acc_low) / acc_low
        print(f"\n📦 Accumulation Check:")
        print(f"   Range: {acc_range*100:.2f}% (need <6%)")
        print(f"   High: {acc_high:.2f}, Low: {acc_low:.2f}")
        
        # Check volume
        acc_avg_vol = acc_window['volume'].mean()
        hist_avg_vol = test_df.iloc[-100:-50]['volume'].mean() if len(test_df) > 100 else acc_avg_vol * 1.5
        print(f"\n📊 Volume Check:")
        print(f"   Acc avg: {acc_avg_vol:.0f}")
        print(f"   Hist avg: {hist_avg_vol:.0f}")
        print(f"   Declining: {acc_avg_vol < hist_avg_vol}")
        
        # Check recent volume spike
        recent = test_df.iloc[-5:]
        avg_vol_20 = test_df['volume'].iloc[-25:-5].mean()
        max_recent_vol = recent['volume'].max()
        print(f"\n🔥 Volume Explosion Check:")
        print(f"   20-bar avg: {avg_vol_20:.0f}")
        print(f"   Max recent (last 5): {max_recent_vol:.0f}")
        print(f"   Ratio: {max_recent_vol/avg_vol_20:.2f}x (need >3x)")
        
        # Run the detector
        result = recognizer.detect_momentum_breakout()
        if result:
            print(f"\n✅ DETECTED: {result['pattern']}")
            print(f"   Target: {result['target']:.2f}")
            print(f"   Stop: {result['stop']:.2f}")
        else:
            print(f"\n❌ NOT DETECTED")
    else:
        print("Not enough weekly data")
else:
    print("Failed to fetch data")
