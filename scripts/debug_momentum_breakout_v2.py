import pandas as pd
from tvDatafeed import TvDatafeed, Interval
from classical_patterns import PatternRecognizer
from data_processor import DataProcessor

# Fetch ACAMD data
tv = TvDatafeed()
df = tv.get_hist(symbol="ACAMD", exchange="EGX", interval=Interval.in_daily, n_bars=300)

if df is not None and not df.empty:
    # Convert to weekly
    weekly_df = DataProcessor.prepare_weekly_data(df)
    
    if weekly_df is not None and len(weekly_df) > 20:
        print(f"📊 Total weekly bars: {len(weekly_df)}")
        print(f"📅 Date range: {weekly_df.index[0]} to {weekly_df.index[-1]}")
        
        # We want to check the period around Nov 2025
        # Let's iterate through the last 10 bars and check criteria for each
        start_idx = max(0, len(weekly_df) - 10)
        
        for i in range(start_idx, len(weekly_df)):
            date = weekly_df.index[i]
            print(f"\n🔍 Checking bar at {date}...")
            
            # Create a window up to this point
            test_df = weekly_df.iloc[:i+1]
            recognizer = PatternRecognizer(test_df)
            
            # --- Manually run checks to see values ---
            
            # 1. Accumulation
            accumulation_start = min(50, len(test_df) - 5)
            accumulation_window = test_df.iloc[-accumulation_start:-3]
            
            if len(accumulation_window) < 8:
                print(f"   ❌ Accumulation window too short: {len(accumulation_window)}")
                continue
                
            acc_high = accumulation_window['high'].max()
            acc_low = accumulation_window['low'].min()
            acc_range = (acc_high - acc_low) / acc_low
            print(f"   📦 Accumulation Range: {acc_range*100:.2f}% (Limit: 10%)")
            
            if acc_range > 0.10:
                print("   ❌ Range too wide")
                continue
                
            # Volume
            acc_avg_vol = accumulation_window['volume'].mean()
            hist_avg_vol = test_df.iloc[-100:-accumulation_start]['volume'].mean() if len(test_df) > 100 else acc_avg_vol * 1.5
            print(f"   📊 Volume: Acc={acc_avg_vol:.0f}, Hist={hist_avg_vol:.0f}")
            
            # 2. Volume Explosion
            recent_bars = test_df.iloc[-5:]
            avg_vol_20 = test_df['volume'].iloc[-25:-5].mean()
            max_recent_vol = recent_bars['volume'].max()
            ratio = max_recent_vol / avg_vol_20 if avg_vol_20 > 0 else 0
            print(f"   🔥 Volume Spike: {ratio:.2f}x (Limit: 3.0x)")
            
            if ratio < 3.0:
                print("   ❌ No volume explosion")
                continue
                
            # 3. Breakout Candle
            # Find the breakout bar (highest volume in last 5 bars)
            volume_spike_idx = recent_bars['volume'].idxmax()
            breakout_idx = test_df.index.get_loc(volume_spike_idx)
            
            breakout_open = test_df['open'].iloc[breakout_idx]
            breakout_close = test_df['close'].iloc[breakout_idx]
            breakout_high = test_df['high'].iloc[breakout_idx]
            breakout_low = test_df['low'].iloc[breakout_idx]
            
            body_pct = (breakout_close - breakout_open) / breakout_open
            print(f"   🕯️ Candle Body: {body_pct*100:.2f}% (Limit: 3%)")
            
            if body_pct < 0.03:
                print("   ❌ Weak candle body")
                continue
                
            candle_range = breakout_high - breakout_low
            upper_wick = breakout_high - breakout_close
            upper_wick_ratio = upper_wick / candle_range if candle_range > 0 else 0
            print(f"   🕯️ Upper Wick: {upper_wick_ratio*100:.2f}% (Limit: 30%)")
            
            if upper_wick_ratio > 0.30:
                print("   ❌ Wick too long")
                continue
                
            if breakout_close <= acc_high:
                print(f"   ❌ Failed to break resistance {acc_high:.2f} (Close: {breakout_close:.2f})")
                continue
                
            print("   ✅ ALL CRITERIA MET! Pattern should be detected.")
            
    else:
        print("Not enough weekly data")
else:
    print("Failed to fetch data")
