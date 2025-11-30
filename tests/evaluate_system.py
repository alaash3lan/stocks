import pandas as pd
import json
import os
from datetime import datetime, timedelta
from classical_patterns import PatternRecognizer
from data_processor import DataProcessor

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

def evaluate_stock(symbol, df):
    trades = []
    in_position = False
    entry_price = 0
    entry_date = None
    pattern_name = ""
    stop_loss = 0
    target = 0
    
    # Start from Jan 1, 2025
    start_date = pd.Timestamp("2025-01-01")
    end_date = pd.Timestamp("2025-11-23")
    
    # Create daily date range
    date_range = pd.date_range(start=start_date, end=end_date, freq='B') # Business days
    
    for current_date in date_range:
        date_str = current_date.strftime('%Y-%m-%d')
        
        # Prepare data (Simulation)
        weekly_df = DataProcessor.prepare_weekly_data(df, end_date=date_str)
        
        if weekly_df is None:
            continue
            
        current_price = weekly_df['close'].iloc[-1]
        
        # Analyze
        recognizer = PatternRecognizer(weekly_df)
        patterns = recognizer.analyze_all()
        
        # Check for Signal
        has_signal = False
        detected_pattern = None
        
        if patterns:
            for p in patterns:
                if p['breakout']:
                    has_signal = True
                    detected_pattern = p
                    break
        
        # Trading Logic
        if not in_position and has_signal:
            # BUY SIGNAL
            in_position = True
            entry_price = current_price
            entry_date = date_str
            pattern_name = detected_pattern['pattern']
            stop_loss = detected_pattern['stop']
            target = detected_pattern['target']
            
        elif in_position:
            # EXIT CONDITIONS (Peter Brandt's Weekly Close Rule)
            # Only check Stop Loss on the last trading day of the week (Thursday for EGX)
            is_end_of_week = current_date.weekday() == 3 # 3 = Thursday
            
            exit_reason = ""
            
            # 1. Signal Disappeared (Pattern Failed on Weekly Close)
            if is_end_of_week and not has_signal:
                exit_reason = "Signal Lost (Weekly Close)"
            
            # 2. Stop Loss (Only on Weekly Close)
            elif is_end_of_week and current_price < stop_loss:
                exit_reason = "Stop Loss (Weekly Close)"
                
            # 3. Catastrophic Stop (Safety Net)
            # If price drops WAY below stop (e.g. 10% extra), exit immediately to prevent ruin
            elif current_price < (stop_loss * 0.9):
                exit_reason = "Catastrophic Stop (Intraday)"
            
            if exit_reason:
                # CLOSE POSITION
                profit_pct = ((current_price - entry_price) / entry_price) * 100
                trades.append({
                    'Symbol': symbol,
                    'Entry Date': entry_date,
                    'Exit Date': date_str,
                    'Pattern': pattern_name,
                    'Entry': entry_price,
                    'Exit': current_price,
                    'Profit %': profit_pct,
                    'Reason': exit_reason
                })
                in_position = False
                
    return trades

def run_evaluation():
    print("🚀 Starting System Reliability Evaluation (Jan 2025 - Nov 2025)")
    print("=" * 60)
    
    symbols = load_compliant_symbols()
    print(f"📋 Analyzing {len(symbols)} stocks day-by-day...")
    
    all_trades = []
    
    for i, symbol in enumerate(symbols):
        print(f"[{i+1}/{len(symbols)}] Processing {symbol}...", end="\r")
        
        ticker = symbol.split(':')[1]
        csv_path = os.path.join(HISTORY_DIR, f"EGX_{ticker}.csv")
        
        if not os.path.exists(csv_path):
            continue
            
        try:
            df = pd.read_csv(csv_path, parse_dates=['datetime'], index_col='datetime')
            stock_trades = evaluate_stock(symbol, df)
            all_trades.extend(stock_trades)
        except Exception as e:
            continue

    print("\n\n📊 SYSTEM PERFORMANCE REPORT")
    print("=" * 60)
    
    if not all_trades:
        print("No trades generated.")
        return

    # Statistics
    total_trades = len(all_trades)
    winning_trades = [t for t in all_trades if t['Profit %'] > 0]
    losing_trades = [t for t in all_trades if t['Profit %'] <= 0]
    
    win_rate = (len(winning_trades) / total_trades) * 100
    avg_gain = sum(t['Profit %'] for t in all_trades) / total_trades
    best_trade = max(all_trades, key=lambda x: x['Profit %'])
    worst_trade = min(all_trades, key=lambda x: x['Profit %'])
    
    print(f"🔹 Total Trades:      {total_trades}")
    print(f"🔹 Win Rate:          {win_rate:.1f}%")
    print(f"🔹 Average Return:    {avg_gain:.1f}%")
    print(f"🔹 Best Trade:        {best_trade['Symbol']} ({best_trade['Profit %']:.1f}%)")
    print(f"🔹 Worst Trade:       {worst_trade['Symbol']} ({worst_trade['Profit %']:.1f}%)")
    print("-" * 60)
    
    print("\n📜 Trade Log:")
    print(f"{'Symbol':<10} | {'Entry':<12} | {'Exit':<12} | {'Pattern':<20} | {'Return':<8} | {'Reason'}")
    print("-" * 90)
    
    for t in all_trades:
        icon = "✅" if t['Profit %'] > 0 else "❌"
        print(f"{t['Symbol']:<10} | {t['Entry Date']:<12} | {t['Exit Date']:<12} | {t['Pattern']:<20} | {icon} {t['Profit %']:<6.1f}% | {t['Reason']}")

if __name__ == "__main__":
    run_evaluation()
