import argparse
import pandas as pd
from datetime import timedelta
from tvDatafeed import TvDatafeed, Interval
from src.analysis.classical_patterns import PatternRecognizer
from src.processing.data_processor import DataProcessor
import os

def run_period_test(symbol, start_date):
    print(f"\n🚀 Simulating Period Analysis for {symbol} starting {start_date}")
    print("=" * 60)
    print("📊 Using Tri-Strategy Algorithm (Classic + Continuation + Trend Following)")
    print()
    
    if ":" not in symbol:
        symbol = f"EGX:{symbol}"
    exchange, ticker = symbol.split(':')
    
    tv = TvDatafeed()
    
    # Fetch enough history
    print("📥 Fetching historical data...")
    try:
        df = tv.get_hist(symbol=ticker, exchange=exchange, interval=Interval.in_daily, n_bars=1000)
    except Exception as e:
        print(f"❌ Error fetching data: {e}")
        return

    if df is None or df.empty:
        print("❌ No data found.")
        return

    # Generate date range
    start_dt = pd.to_datetime(start_date)
    end_dt = pd.Timestamp.now()
    date_range = pd.date_range(start=start_dt, end=end_dt)
    
    results = []
    
    print(f"🔄 Processing {len(date_range)} days (this may take a moment)...")
    
    # Track previous trend state to avoid duplicate signals
    prev_trend_signal = "NEUTRAL"
    
    for current_date in date_range:
        date_str = current_date.strftime('%Y-%m-%d')
        
        # Prepare data up to current_date
        weekly_df = DataProcessor.prepare_weekly_data(df, end_date=date_str)
        
        if weekly_df is None or len(weekly_df) < 30:
            continue
            
        # Tri-Strategy Analysis
        recognizer = PatternRecognizer(weekly_df)
        classic_patterns = recognizer.analyze_classic()
        continuation_patterns = recognizer.analyze_continuation()
        trend_signal = recognizer.detect_trend_following()
        
        # Volume Analysis
        avg_volume = weekly_df['volume'].rolling(20).mean().iloc[-1]
        current_volume = weekly_df['volume'].iloc[-1]
        volume_spike = current_volume > (avg_volume * 1.5)
        
        # Advanced Indicators
        obv_div = recognizer.detect_obv_divergence()
        atr_data = recognizer.calculate_atr_stop()
        bb_squeeze = recognizer.detect_bollinger_squeeze()
        
        obv_signal = obv_div['signal'] if obv_div else "-"
        atr_stop = atr_data['stop_loss'] if atr_data else 0
        squeeze_on = "⚠️" if bb_squeeze else "-"
        
        current_price = float(weekly_df['close'].iloc[-1])
        
        # Collect all signals
        signals = []
        strategies = []
        patterns = []
        targets = []
        supports = []
        
        # Track active trend separately (for accurate signal strength calculation)
        active_trend_signal = None
        trend_signal_logged = False  # Track if trend was added to signals list
        if trend_signal and trend_signal.get('signal') in ['BUY', 'SELL']:
            active_trend_signal = trend_signal['signal']
        
        # 1. Classic Patterns
        if classic_patterns:
            for p in classic_patterns:
                if p['breakout']:
                    signals.append('BUY')
                    strategies.append('Classic')
                    patterns.append(p['pattern'])
                    targets.append(p['target'])
                    supports.append(p.get('support', '-'))
        
        # 2. Continuation Patterns
        if continuation_patterns:
            for p in continuation_patterns:
                if p['breakout']:
                    signals.append('BUY')
                    strategies.append('Continuation')
                    patterns.append(p['pattern'])
                    targets.append(p['target'])
                    supports.append(p.get('support', '-'))
        
        # 3. Trend Following (only DISPLAY on signal change, but always COUNT if active)
        if trend_signal['signal'] in ['BUY', 'SELL'] and trend_signal['signal'] != prev_trend_signal:
            signals.append(trend_signal['signal'])
            strategies.append('Trend')
            patterns.append(f"MA Crossover ({trend_signal['signal']})")
            targets.append(0)  # Open target
            supports.append('-') # Trend doesn't have explicit support pattern
            trend_signal_logged = True
        
        prev_trend_signal = trend_signal['signal']
        
        # Determine final signal (include active trend even if not displayed)
        if signals or active_trend_signal:
            buy_count = signals.count('BUY')
            sell_count = signals.count('SELL')
            
            # Add active trend to count (only if not already added to signals list)
            if active_trend_signal == 'BUY' and not trend_signal_logged:
                buy_count += 1
            elif active_trend_signal == 'SELL' and not trend_signal_logged:
                sell_count += 1
            
            if buy_count >= 2:
                final_signal = "STRONG BUY"
                confidence = "High"
            elif buy_count == 1:
                final_signal = "BUY"
                confidence = "Medium"
            elif sell_count >= 1:
                final_signal = "SELL"
                confidence = "Medium"
            else:
                final_signal = "NEUTRAL"
                confidence = "Low"
            
            # Record each signal
            if not signals and active_trend_signal:
                # Case: Active trend but no new signals to display
                # We still want to show the daily status
                results.append({
                    'Date': date_str,
                    'Price': current_price,
                    'Signal': active_trend_signal,
                    'Confidence': 'Medium',
                    'Strategy': 'Trend (Active)',
                    'Pattern': '-',
                    'Target': 0,
                    'Support': '-',
                    'Volume': 'High' if volume_spike else 'Normal',
                    'OBV': obv_signal,
                    'ATR_Stop': atr_stop,
                    'Squeeze': squeeze_on
                })
            else:
                for i, sig in enumerate(signals):
                    results.append({
                        'Date': date_str,
                        'Price': current_price,
                        'Signal': final_signal if i == 0 else sig,  # Show consensus on first, individual on others
                        'Confidence': confidence if i == 0 else '-',
                        'Strategy': strategies[i],
                        'Pattern': patterns[i],
                        'Target': targets[i],
                        'Support': supports[i],
                        'Volume': 'High' if volume_spike else 'Normal',
                        'OBV': obv_signal,
                        'ATR_Stop': atr_stop,
                        'Squeeze': squeeze_on
                    })
        else:
            # No signals
            results.append({
                'Date': date_str,
                'Price': current_price,
                'Signal': 'NEUTRAL',
                'Confidence': 'Low',
                'Strategy': '-',
                'Pattern': '-',
                'Target': '-',
                'Support': '-',
                'Volume': 'High' if volume_spike else 'Normal',
                'OBV': obv_signal,
                'ATR_Stop': atr_stop,
                'Squeeze': squeeze_on
            })
    
    # Save to file in dedicated period folder
    output_dir = "results/period_tests"
    os.makedirs(output_dir, exist_ok=True)
    output_file = os.path.join(output_dir, f"{ticker}_period_test.md")
    
    with open(output_file, 'w') as f:
        f.write(f"# 📅 Period Analysis: {symbol} (Tri-Strategy)\n")
        f.write(f"**Start Date:** {start_date}\n")
        f.write(f"**End Date:** {end_dt.strftime('%Y-%m-%d')}\n")
        f.write(f"**Total Days:** {len(date_range)}\n\n")
        
        # Summary
        buy_signals = sum(1 for r in results if r['Signal'] in ['BUY', 'STRONG BUY'])
        sell_signals = sum(1 for r in results if r['Signal'] == 'SELL')
        
        f.write("## 📊 Summary\n")
        f.write(f"- **Buy Signals:** {buy_signals}\n")
        f.write(f"- **Sell Signals:** {sell_signals}\n")
        f.write(f"- **Neutral Days:** {len(results) - buy_signals - sell_signals}\n\n")
        
        f.write("## 📈 Detailed Timeline\n")
        f.write("| Date | Price | Signal | Confidence | Strategy | Pattern | Target | ATR Stop | Support | Volume | OBV | Squeeze |\n")
        f.write("|---|---|---|---|---|---|---|---|---|---|---|---|\n")
        
        for r in results:
            target = f"{r['Target']:.2f}" if isinstance(r['Target'], (int, float)) and r['Target'] > 0 else r['Target']
            atr_stop_display = f"{r['ATR_Stop']:.2f}" if isinstance(r['ATR_Stop'], (int, float)) and r['ATR_Stop'] > 0 else "-"
            
            f.write(f"| {r['Date']} | {r['Price']:.2f} | {r['Signal']} | {r['Confidence']} | {r['Strategy']} | {r['Pattern']} | {r['Target']} | {atr_stop_display} | {r['Support']} | {r['Volume']} | {r['OBV']} | {r['Squeeze']} |\n")
        
        f.write("\n---\n")
        f.write("**Legend:**\n")
        f.write("- **Signal:** STRONG BUY (2+ strategies), BUY, SELL, NEUTRAL\n")
        f.write("- **Volume:** High (>1.5x avg), Normal\n")
        f.write("- **Squeeze:** Bollinger Band Squeeze (Breakout Imminent)\n")
        f.write("- **OBV:** Hidden Accumulation/Distribution\n")
        f.write("- **ATR Stop:** Dynamic Trailing Stop Loss\n")
        f.write("- **Strategies:** Classic (Reversal), Continuation (Momentum), Trend (MA Crossover)\n")
        
    print(f"\n✅ Analysis complete! Results saved to: {output_file}")
    print(f"📄 View file: {output_file}")
    print(f"\n📊 Quick Stats:")
    print(f"   Buy Signals: {buy_signals}")
    print(f"   Sell Signals: {sell_signals}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--single', type=str, required=True)
    parser.add_argument('--start-date', type=str, required=True)
    args = parser.parse_args()
    run_period_test(args.single, args.start_date)
