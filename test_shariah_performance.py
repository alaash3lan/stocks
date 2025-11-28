import pandas as pd
import json
import os
from datetime import datetime, timedelta
from classical_patterns import PatternRecognizer
from trendline_analysis import TrendlineAnalyzer

# Configuration
RESULTS_DIR = "results/latest"
HISTORY_DIR = os.path.join(RESULTS_DIR, "history_islamic")
COMPLIANT_FILE = os.path.join(RESULTS_DIR, "compliant_stocks.json")

def load_compliant_symbols():
    try:
        with open(COMPLIANT_FILE, 'r') as f:
            data = json.load(f)
        return [s['symbol'] for s in data['compliant_stocks']]
    except Exception as e:
        print(f"Error loading compliant list: {e}")
        return []

def backtest_stock(symbol, df):
    signals = []
    
    # Start from Jan 1, 2025
    start_date = pd.Timestamp("2025-01-01")
    end_date = pd.Timestamp("2025-11-23")
    
    current_date = start_date
    while current_date <= end_date:
        # Use Unified Data Processor
        from data_processor import DataProcessor
        weekly_df = DataProcessor.prepare_weekly_data(df, end_date=current_date)
        
        if weekly_df is None:
            current_date += timedelta(weeks=1)
            continue
            
        # Run Analysis
        recognizer = PatternRecognizer(weekly_df)
        patterns = recognizer.analyze_all()
        
        # Check for Breakouts
        for p in patterns:
            if p['breakout']:
                # We found a signal! Now check future performance
                entry_price = weekly_df['close'].iloc[-1]
                signal_date = weekly_df.index[-1]
                
                # Look ahead 4, 8, 12 weeks
                future_data = df[df.index > current_date]
                
                max_gain = 0
                max_loss = 0
                outcome = "Unknown"
                
                if not future_data.empty:
                    # Check next 12 weeks (approx 60 trading days)
                    horizon = future_data.iloc[:60] 
                    highest_price = horizon['high'].max()
                    lowest_price = horizon['low'].min()
                    
                    max_gain = ((highest_price - entry_price) / entry_price) * 100
                    max_loss = ((lowest_price - entry_price) / entry_price) * 100
                    
                    if max_gain > 10: outcome = "✅ WIN (>10%)"
                    elif max_gain > 5: outcome = "✅ WIN (>5%)"
                    elif max_loss < -10: outcome = "❌ LOSS (<-10%)"
                    else: outcome = "⚪ STAGNANT"

                signals.append({
                    'date': signal_date.strftime('%Y-%m-%d'),
                    'symbol': symbol,
                    'pattern': p['pattern'],
                    'entry': entry_price,
                    'max_gain': max_gain,
                    'outcome': outcome
                })
                
                # Skip next 4 weeks to avoid duplicate signals for same move
                current_date += timedelta(weeks=4)
                break
        
        current_date += timedelta(weeks=1)
        
    return signals

def run():
    print("🚀 Starting Shariah Market Backtest (2025)...")
    symbols = load_compliant_symbols()
    print(f"📋 Found {len(symbols)} compliant stocks.")
    
    all_signals = []
    
    for i, symbol in enumerate(symbols):
        print(f"[{i+1}/{len(symbols)}] Testing {symbol}...", end="\r")
        
        # Load History
        ticker = symbol.split(':')[1]
        csv_path = os.path.join(HISTORY_DIR, f"EGX_{ticker}.csv")
        
        if not os.path.exists(csv_path):
            # Try fetching if not exists (or skip)
            continue
            
        try:
            df = pd.read_csv(csv_path, parse_dates=['datetime'], index_col='datetime')
            stock_signals = backtest_stock(symbol, df)
            all_signals.extend(stock_signals)
        except Exception as e:
            continue

    print("\n\n📊 BACKTEST RESULTS (2025)")
    print("=" * 60)
    
    if not all_signals:
        print("No signals found in 2025.")
    else:
        # Sort by date
        all_signals.sort(key=lambda x: x['date'])
        
        print(f"{'Date':<12} | {'Symbol':<10} | {'Pattern':<25} | {'Entry':<8} | {'Max Gain':<10} | {'Outcome'}")
        print("-" * 90)
        
        wins = 0
        for s in all_signals:
            print(f"{s['date']:<12} | {s['symbol']:<10} | {s['pattern']:<25} | {s['entry']:<8.2f} | {s['max_gain']:<9.1f}% | {s['outcome']}")
            if "WIN" in s['outcome']: wins += 1
            
        print("-" * 90)
        print(f"Total Signals: {len(all_signals)}")
        print(f"Win Rate: {(wins/len(all_signals))*100:.1f}%")

if __name__ == "__main__":
    run()
