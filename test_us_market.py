import pandas as pd
import pandas_ta as ta
from tvDatafeed import TvDatafeed, Interval
import os
import time
import random
from datetime import datetime, timedelta
from classical_patterns import PatternRecognizer

# Configuration
STOCKS_TO_TEST = [
    'NASDAQ:AAPL', 'NASDAQ:TSLA', 'NASDAQ:NVDA', 'NASDAQ:AMD', 'NASDAQ:MSFT',
    'NASDAQ:GOOGL', 'NASDAQ:AMZN', 'NASDAQ:META', 'NASDAQ:NFLX', 'NASDAQ:INTC'
]
START_DATE = datetime(2008, 1, 1)
END_DATE = datetime(2009, 1, 1)
NUM_TESTS = 30
OUTPUT_FILE = 'results/latest/us_market_2008_backtest.md'

def fetch_full_history(tv, symbol):
    try:
        exchange, ticker = symbol.split(':')
        # Fetch 6000 days to ensure we reach back to 2008
        df = tv.get_hist(symbol=ticker, exchange=exchange, interval=Interval.in_daily, n_bars=6000)
        return df
    except:
        return None

def backtest_stock(df, symbol):
    results = []
    
    dates = []
    delta = END_DATE - START_DATE
    for _ in range(NUM_TESTS):
        random_days = random.randrange(delta.days)
        dates.append(START_DATE + timedelta(days=random_days))
    dates.sort()
    
    for test_date in dates:
        # Slice data up to test_date
        past_data = df[df.index <= test_date].copy()
        future_data = df[df.index > test_date].copy()
        
        if len(past_data) < 100: continue
        
        # --- RESAMPLE TO WEEKLY ---
        weekly_df = past_data.resample('W').agg({
            'open': 'first',
            'high': 'max',
            'low': 'min',
            'close': 'last',
            'volume': 'sum'
        }).dropna()
        
        if len(weekly_df) < 20: continue
        # --------------------------

        # Run Pattern Recognition on Weekly Data
        recognizer = PatternRecognizer(weekly_df)
        patterns = recognizer.analyze_all()
        
        if not patterns:
            continue
            
        # Evaluate Outcome
        for p in patterns:
            if not p['breakout']: continue
            
            entry_price = weekly_df['close'].iloc[-1]
            target_price = p['target']
            stop_price = p['stop']
            
            outcome = "PENDING"
            pnl = 0.0
            
            # Check future 90 days
            for i in range(min(90, len(future_data))):
                curr_price = future_data['close'].iloc[i]
                
                if curr_price >= target_price:
                    outcome = "WIN"
                    pnl = (target_price - entry_price) / entry_price
                    break
                if curr_price <= stop_price:
                    outcome = "LOSS"
                    pnl = (stop_price - entry_price) / entry_price
                    break
            
            if outcome == "PENDING":
                final_price = future_data['close'].iloc[min(89, len(future_data)-1)]
                pnl = (final_price - entry_price) / entry_price
                outcome = "TIMEOUT"

            results.append({
                'date': test_date,
                'symbol': symbol,
                'pattern': p['pattern'],
                'quality': p['quality'],
                'outcome': outcome,
                'pnl': pnl * 100
            })
            
    return results

def main():
    print("🚀 Starting US Market Backtest (Weekly)...")
    tv = TvDatafeed()
    all_results = []
    
    for symbol in STOCKS_TO_TEST:
        print(f"Analyzing {symbol}...")
        df = fetch_full_history(tv, symbol)
        if df is not None:
            res = backtest_stock(df, symbol)
            all_results.extend(res)
            
    # Generate Report
    with open(OUTPUT_FILE, 'w') as f:
        f.write("# 🇺🇸 US Market Classical Pattern Backtest\n\n")
        f.write(f"**Test Period:** {START_DATE.date()} to {END_DATE.date()}\n")
        f.write(f"**Timeframe:** Weekly Candles\n\n")
        
        wins = [r for r in all_results if r['outcome'] == 'WIN']
        losses = [r for r in all_results if r['outcome'] == 'LOSS']
        
        win_rate = len(wins) / (len(wins) + len(losses)) * 100 if (wins or losses) else 0
        
        f.write(f"## Summary\n")
        f.write(f"- **Total Patterns Found:** {len(all_results)}\n")
        f.write(f"- **Win Rate:** {win_rate:.1f}%\n")
        f.write(f"- **Wins:** {len(wins)} | **Losses:** {len(losses)}\n\n")
        
        f.write("## Detailed Log\n")
        f.write("| Date | Symbol | Pattern | Quality | Outcome | PnL |\n")
        f.write("|---|---|---|---|---|---|\n")
        
        for r in all_results:
            emoji = "✅" if r['outcome'] == 'WIN' else "❌" if r['outcome'] == 'LOSS' else "⏳"
            f.write(f"| {r['date'].date()} | {r['symbol']} | {r['pattern']} | {r['quality']} | {emoji} {r['outcome']} | {r['pnl']:.1f}% |\n")
            
    print(f"✅ Backtest Complete! Report: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
