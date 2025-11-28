import argparse
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from tvDatafeed import TvDatafeed, Interval
from classical_patterns import PatternRecognizer
from data_processor import DataProcessor
import os
import json
import time

class Backtester:
    def __init__(self, start_date, initial_capital=100000):
        self.start_date = start_date
        self.initial_capital = initial_capital
        self.tv = TvDatafeed()
        self.results = []
        self.trades = []
        
    def fetch_data(self, symbol):
        try:
            exchange, ticker = symbol.split(':') if ':' in symbol else ('EGX', symbol)
            df = self.tv.get_hist(symbol=ticker, exchange=exchange, interval=Interval.in_daily, n_bars=1000)
            return df
        except Exception as e:
            print(f"Error fetching {symbol}: {e}")
            return None

    def run_backtest(self, symbol):
        print(f"Testing {symbol}...")
        df = self.fetch_data(symbol)
        if df is None or df.empty: return
        
        # Prepare simulation dates
        start_dt = pd.to_datetime(self.start_date)
        end_dt = pd.Timestamp.now()
        date_range = pd.date_range(start=start_dt, end=end_dt)
        
        active_trade = None
        
        for current_date in date_range:
            date_str = current_date.strftime('%Y-%m-%d')
            
            # Get data up to today (simulate real-time)
            # Optimization: Don't re-process everything every day, but for accuracy we slice
            # To speed up, we can just slice the already fetched DF
            mask = df.index <= current_date
            current_df = df.loc[mask]
            
            if len(current_df) < 60: continue
            
            # Weekly conversion
            weekly_df = DataProcessor.prepare_weekly_data(current_df)
            if weekly_df is None or len(weekly_df) < 30: continue
            
            current_price = float(current_df['close'].iloc[-1])
            current_high = float(current_df['high'].iloc[-1])
            current_low = float(current_df['low'].iloc[-1])
            
            # Manage Active Trade
            if active_trade:
                # Check Stop Loss
                if current_low <= active_trade['stop_loss']:
                    active_trade['exit_price'] = active_trade['stop_loss']
                    active_trade['exit_date'] = date_str
                    active_trade['result'] = 'LOSS'
                    active_trade['pnl_pct'] = (active_trade['exit_price'] - active_trade['entry_price']) / active_trade['entry_price']
                    self.trades.append(active_trade)
                    active_trade = None
                    continue
                
                # Check Target
                elif current_high >= active_trade['target']:
                    active_trade['exit_price'] = active_trade['target']
                    active_trade['exit_date'] = date_str
                    active_trade['result'] = 'WIN'
                    active_trade['pnl_pct'] = (active_trade['exit_price'] - active_trade['entry_price']) / active_trade['entry_price']
                    self.trades.append(active_trade)
                    active_trade = None
                    continue
                    
                # Update duration
                active_trade['duration'] += 1
                continue # Don't enter new trade if one is active
            
            # Look for Entry Signals
            recognizer = PatternRecognizer(weekly_df)
            
            # 1. Classic
            classic_patterns = recognizer.analyze_classic()
            # 2. Continuation
            continuation_patterns = recognizer.analyze_continuation()
            # 3. Trend
            trend_signal = recognizer.detect_trend_following()
            
            # Volume
            avg_vol = weekly_df['volume'].rolling(20).mean().iloc[-1]
            curr_vol = weekly_df['volume'].iloc[-1]
            vol_spike = curr_vol > (avg_vol * 1.5)
            
            signal = "NEUTRAL"
            target = 0
            stop = 0
            reason = ""
            
            # Priority: Classic > Continuation > Trend
            if classic_patterns:
                for p in classic_patterns:
                    if p['breakout'] and 'Bullish' in p['pattern']:
                        signal = "BUY"
                        target = p['target']
                        stop = p['stop']
                        reason = f"Classic: {p['pattern']}"
                        break
            
            if signal == "NEUTRAL" and continuation_patterns:
                for p in continuation_patterns:
                    if p['breakout']:
                        signal = "BUY"
                        target = p['target']
                        stop = p.get('stop', current_price * 0.95)
                        reason = f"Continuation: {p['pattern']}"
                        break
                        
            if signal == "NEUTRAL" and trend_signal['signal'] == 'BUY':
                # Only enter trend if not already in trend (simplified)
                signal = "BUY"
                target = current_price * 1.2 # 20% target for trend
                stop = trend_signal.get('stop', current_price * 0.90)
                reason = "Trend Following"
            
            # Enter Trade
            if signal == "BUY":
                active_trade = {
                    'symbol': symbol,
                    'entry_date': date_str,
                    'entry_price': current_price,
                    'target': target,
                    'stop_loss': stop,
                    'reason': reason,
                    'volume_spike': vol_spike,
                    'duration': 0
                }
                
    def generate_report(self):
        if not self.trades:
            print("No trades generated.")
            return
            
        df_trades = pd.DataFrame(self.trades)
        
        total_trades = len(df_trades)
        wins = len(df_trades[df_trades['result'] == 'WIN'])
        losses = len(df_trades[df_trades['result'] == 'LOSS'])
        win_rate = (wins / total_trades) * 100 if total_trades > 0 else 0
        avg_return = df_trades['pnl_pct'].mean() * 100
        
        print("\n📊 Backtest Results Summary")
        print("=" * 40)
        print(f"Total Trades: {total_trades}")
        print(f"Wins: {wins} ({win_rate:.1f}%)")
        print(f"Losses: {losses}")
        print(f"Avg Return: {avg_return:.2f}%")
        
        # Save detailed report
        report_file = f"results/latest/backtest_report_{datetime.now().strftime('%Y%m%d')}.md"
        with open(report_file, 'w') as f:
            f.write("# 🧪 Backtest Performance Report\n\n")
            f.write(f"**Period:** {self.start_date} to Present\n")
            f.write(f"**Total Trades:** {total_trades}\n")
            f.write(f"**Win Rate:** {win_rate:.1f}%\n")
            f.write(f"**Avg Return:** {avg_return:.2f}%\n\n")
            
            f.write("## 📝 Trade Log\n")
            f.write("| Symbol | Entry Date | Exit Date | Reason | Entry | Exit | Result | PnL % |\n")
            f.write("|---|---|---|---|---|---|---|---|\n")
            
            for t in self.trades:
                icon = "✅" if t['result'] == 'WIN' else "❌"
                f.write(f"| {t['symbol']} | {t['entry_date']} | {t['exit_date']} | {t['reason']} | {t['entry_price']:.2f} | {t['exit_price']:.2f} | {icon} {t['result']} | {t['pnl_pct']*100:.1f}% |\n")
                
        print(f"Detailed report saved to {report_file}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--symbols', type=str, help="Comma separated symbols (e.g. COMI,ESRS)")
    parser.add_argument('--all', action='store_true', help="Run on all stocks in stocks_data.json")
    parser.add_argument('--start-date', type=str, default="2024-01-01")
    args = parser.parse_args()
    
    tester = Backtester(args.start_date)
    
    symbols = []
    if args.symbols:
        symbols = [s.strip() for s in args.symbols.split(',')]
    elif args.all:
        try:
            with open("results/latest/stocks_data.json", "r") as f:
                data = json.load(f)
                symbols = [d['symbol'] for d in data]
        except:
            print("Could not load stocks_data.json. Using default list.")
            symbols = ["EGX:COMI", "EGX:ESRS", "EGX:HRHO", "EGX:ETEL"]
    else:
        symbols = ["EGX:COMI", "EGX:ESRS"] # Default test
        
    for sym in symbols:
        if ":" not in sym: sym = f"EGX:{sym}"
        tester.run_backtest(sym)
        
    tester.generate_report()
