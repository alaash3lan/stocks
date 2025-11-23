#!/usr/bin/env python3
"""
Unified Market Analyzer - Egyptian Stock Market
Four modes:
1. --all: Collect & Analyze ALL market stocks
2. --islamic-analysis: Collect & Analyze ONLY Islamic-compliant stocks (requires list)
3. --single SYMBOL: Collect & Analyze a specific stock
4. --screen-islamic: Generate the list of Islamic-compliant stocks

Usage:
    python market_analyzer.py --all
    python market_analyzer.py --islamic-analysis
    python market_analyzer.py --single ABUK
    python market_analyzer.py --screen-islamic
    python market_analyzer.py  (interactive menu)
"""

import argparse
import json
import os
import time
import datetime
import re
from dataclasses import dataclass
from typing import List, Optional
from enum import Enum

import requests
import pandas as pd
import pandas_ta as ta
from tvDatafeed import TvDatafeed, Interval

# Import new modules
from classical_patterns import PatternRecognizer
from trendline_analysis import TrendlineAnalyzer

# ============================================================================
# CONFIGURATION
# ============================================================================

BASE_URL = "https://screener-facade.tradingview.com/screener-facade/api/v1/screener-table/scan"
CATEGORIES = ["overview", "performance", "valuation", "dividends", "profitability",
              "incomeStatement", "balanceSheet", "cashFlow", "technicals"]
HEADERS = {
    "accept": "application/json",
    "accept-language": "en-US,en;q=0.9",
    "content-type": "text/plain;charset=UTF-8",
    "origin": "https://www.tradingview.com",
    "referer": "https://www.tradingview.com/",
    "user-agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
}

# ============================================================================
# DATA CLASSES
# ============================================================================

class ShariahStatus(Enum):
    COMPLIANT = "✅ COMPLIANT"
    NON_COMPLIANT = "❌ NON-COMPLIANT"
    INSUFFICIENT_DATA = "⚠️ INSUFFICIENT DATA"

@dataclass
class StockAnalysis:
    symbol: str
    name: str
    sector: Optional[str]
    status: ShariahStatus
    debt_ratio: Optional[float]
    reasoning: str
    market_cap: Optional[float]
    total_debt: Optional[float]

# ============================================================================
# MARKET ANALYZER CLASS
# ============================================================================

class MarketAnalyzer:
    PROHIBITED_SECTORS = {'Finance', 'Banking', 'Insurance', 'Tobacco', 'Alcohol', 'Gambling'}
    KNOWN_LENDING_COMPANIES = {
        'EGX:FWRY', 'EGX:EFIH', 'EGX:RAYA', 'EGX:CNFN', 'EGX:BTFH', 'EGX:CICH',
        'EGX:HRHO', 'EGX:ADIB', 'EGX:COMI', 'EGX:HDBK', 'EGX:QNBA', 'EGX:SAUD',
        'EGX:VALU', 'EGX:RKAZ', 'EGX:GMCI'
    }
    MAX_DEBT_RATIO = 30.0
    
    def __init__(self):
        # Use a fixed directory for easy access
        self.output_dir = os.path.join("results", "latest")
        os.makedirs(self.output_dir, exist_ok=True)
        print(f"📁 Output directory: {self.output_dir}")
        self.tv = TvDatafeed()
    
    # ========================================================================
    # HELPER FUNCTIONS
    # ========================================================================

    def fetch_category(self, category):
        """Fetches data for a specific category with pagination."""
        print(f"  Fetching category: {category}")
        category_data = {}
        range_size = 100
        current_start = 0
        
        while True:
            params = {"id": "stocks_market_movers.all_stocks", "version": "46",
                     "columnset_id": category, "market": "egypt"}
            payload = {"lang": "en", "range": [current_start, current_start + range_size]}
            
            try:
                response = requests.post(BASE_URL, params=params, headers=HEADERS,
                                       data=json.dumps(payload))
                response.raise_for_status()
                data = response.json()
                
                total_count = data.get("totalCount", 0)
                symbols = data.get("symbols", [])
                columns_data = data.get("data", [])
                
                if not symbols:
                    break
                
                col_names = []
                seen_cols = {}
                for col in columns_data:
                    col_id = col.get("id")
                    if col_id in seen_cols:
                        seen_cols[col_id] += 1
                        col_name = f"{col_id}_{seen_cols[col_id]}"
                    else:
                        seen_cols[col_id] = 0
                        col_name = col_id
                    col_names.append(col_name)
                
                for i, symbol in enumerate(symbols):
                    if symbol not in category_data:
                        category_data[symbol] = {}
                    for j, col_name in enumerate(col_names):
                        raw_values = columns_data[j].get("rawValues", [])
                        if i < len(raw_values):
                            category_data[symbol][col_name] = raw_values[i]
                
                current_start += range_size
                if current_start >= total_count:
                    break
                time.sleep(0.5)
                
            except Exception as e:
                print(f"    Error: {e}")
                break
        
        return category_data
    
    def fetch_history(self, symbol, output_dir, n_bars=500):
        """Fetches historical OHLCV data (approx 24 months for Weekly analysis)."""
        try:
            exchange, ticker = symbol.split(":") if ":" in symbol else ("EGX", symbol)
            hist = self.tv.get_hist(symbol=ticker, exchange=exchange,
                              interval=Interval.in_daily, n_bars=n_bars)
            if hist is None or hist.empty:
                return None
            filename = symbol.replace(":", "_")
            hist.to_csv(os.path.join(output_dir, f"{filename}.csv"))
            return hist
        except Exception as e:
            return None

    def analyze_technical(self, df, symbol):
        """Performs technical analysis on a dataframe (Weekly Timeframe)."""
        if df is None or len(df) < 50:
            return None
            
        # Resample to Weekly Timeframe (Peter Brandt's Rule)
        # Logic: Open=First, High=Max, Low=Min, Close=Last, Volume=Sum
        weekly_df = df.resample('W').agg({
            'open': 'first',
            'high': 'max',
            'low': 'min',
            'close': 'last',
            'volume': 'sum'
        }).dropna()
        
        if len(weekly_df) < 20: # Need at least 20 weeks of data
            return None

        # Classical Pattern Recognition (on Weekly Data)
        recognizer = PatternRecognizer(weekly_df)
        patterns = recognizer.analyze_all()
        
        # Trendline Analysis (on Weekly Data)
        trend_analyzer = TrendlineAnalyzer(weekly_df)
        trend_breakout = trend_analyzer.find_trendline('resistance')
        trend_breakdown = trend_analyzer.find_trendline('support')
        
        # Basic Indicators (Weekly Context)
        last_close = weekly_df['close'].iloc[-1]
        avg_vol = weekly_df['volume'].rolling(10).mean().iloc[-1] # 10-week avg
        curr_vol = weekly_df['volume'].iloc[-1]
        vol_spike = curr_vol > (avg_vol * 1.5)
        
        return {
            'symbol': symbol,
            'price': last_close,
            'patterns': patterns,
            'trend_breakout': trend_breakout,
            'trend_breakdown': trend_breakdown,
            'volume_spike': vol_spike
        }

    # ========================================================================
    # MODE 1: COLLECT & ANALYZE ALL
    # ========================================================================
    
    def run_all_market(self):
        """Mode 1: Collect & Analyze ALL market stocks."""
        print("\n🌍 Mode 1: Collect & Analyze ALL Market Stocks")
        print("=" * 60)
        
        # 1. Collect Data
        print("📥 Collecting Market Data...")
        all_data = {}
        for category in CATEGORIES:
            cat_data = self.fetch_category(category)
            for symbol, data in cat_data.items():
                if symbol not in all_data:
                    all_data[symbol] = {"symbol": symbol}
                all_data[symbol].update(data)
        
        result_list = list(all_data.values())
        stocks_file = os.path.join(self.output_dir, "stocks_data.json")
        with open(stocks_file, "w") as f:
            json.dump(result_list, f, indent=4)
        print(f"✅ Saved {len(result_list)} stocks to stocks_data.json")
        
        # 2. Analyze All
        print(f"\n📊 Analyzing {len(result_list)} stocks...")
        history_dir = os.path.join(self.output_dir, "history")
        os.makedirs(history_dir, exist_ok=True)
        
        analysis_results = []
        for i, stock in enumerate(result_list):
            symbol = stock["symbol"]
            print(f"  [{i+1}/{len(result_list)}] Analyzing {symbol}...", end="")
            
            df = self.fetch_history(symbol, history_dir)
            if df is not None:
                res = self.analyze_technical(df, symbol)
                if res:
                    analysis_results.append(res)
                print(" ✓")
            else:
                print(" ✗")
            time.sleep(0.5)
            
        # Save Report
        self.save_technical_report(analysis_results, "all_market_analysis.md")

    # ========================================================================
    # MODE 2: COLLECT & ANALYZE ISLAMIC ONLY
    # ========================================================================

    def run_islamic_analysis(self):
        """Mode 2: Collect & Analyze ONLY Islamic-compliant stocks."""
        print("\n☪️ Mode 2: Collect & Analyze Islamic Stocks")
        print("=" * 60)
        
        # Load compliant list
        try:
            compliant_file = self.find_latest_file("compliant_stocks.md")
            print(f"📖 Reading compliant list from: {compliant_file}")
        except FileNotFoundError:
            print("❌ No compliant_stocks.md found. Run Mode 4 (Generate Islamic List) first.")
            return

        symbols = []
        with open(compliant_file, 'r') as f:
            for line in f:
                match = re.search(r'\|\s*(EGX:[A-Z0-9]+)\s*\|', line)
                if match:
                    symbols.append(match.group(1))
        
        print(f"📋 Found {len(symbols)} compliant stocks.")
        
        # Analyze
        history_dir = os.path.join(self.output_dir, "history_islamic")
        os.makedirs(history_dir, exist_ok=True)
        
        analysis_results = []
        for i, symbol in enumerate(symbols):
            print(f"  [{i+1}/{len(symbols)}] Analyzing {symbol}...", end="")
            
            df = self.fetch_history(symbol, history_dir)
            if df is not None:
                res = self.analyze_technical(df, symbol)
                if res:
                    analysis_results.append(res)
                print(" ✓")
            else:
                print(" ✗")
            time.sleep(0.5)
            
        self.save_technical_report(analysis_results, "islamic_market_analysis.md")

    # ========================================================================
    # MODE 3: COLLECT & ANALYZE SPECIFIC STOCK
    # ========================================================================
    
    def run_single_stock(self, symbol):
        """Mode 3: Collect & Analyze a specific stock."""
        print(f"\n📈 Mode 3: Single Stock Analysis - {symbol}")
        print("=" * 60)
        
        if ":" not in symbol:
            symbol = f"EGX:{symbol}"
        
        print(f"📊 Fetching data for {symbol}...")
        df = self.fetch_history(symbol, self.output_dir, n_bars=250)
        
        if df is None:
            print("❌ No data available.")
            return
            
        res = self.analyze_technical(df, symbol)
        if not res:
            print("❌ Insufficient data for analysis.")
            return
            
        # Generate Report
        report_file = os.path.join(self.output_dir, f"{symbol.split(':')[1]}_analysis.md")
        with open(report_file, 'w') as f:
            f.write(f"# 📊 Classical Analysis: {symbol}\n\n")
            f.write(f"**Date:** {datetime.datetime.now().strftime('%Y-%m-%d')}\n")
            f.write(f"**Price:** {res['price']:.2f}\n\n")
            
            f.write("## 🏛️ Chart Patterns\n")
            if res['patterns']:
                for p in res['patterns']:
                    f.write(f"- **{p['pattern']}** ({p['quality']})\n")
                    f.write(f"  - Breakout: {'✅ Yes' if p['breakout'] else '❌ No'}\n")
                    f.write(f"  - Target: {p['target']:.2f}\n")
                    f.write(f"  - Stop: {p['stop']:.2f}\n\n")
            else:
                f.write("No clear classical patterns detected.\n\n")
            
            f.write("## 📉 Trendline Analysis\n")
            if res['trend_breakout']:
                tb = res['trend_breakout']
                f.write(f"- **🔥 Downtrend Breakout Detected!**\n")
                f.write(f"  - Touches: {tb['touches']}\n")
                f.write(f"  - Breakout Price: {tb['breakout_price']:.2f}\n")
            else:
                f.write("No major trendline breakouts.\n")
            
            f.write("\n## 📊 Volume Analysis\n")
            if res['volume_spike']:
                f.write("- ✅ **High Volume Spike** (Confirmation Signal)\n")
            else:
                f.write("- Normal Volume\n")

            f.write("\n## 💡 Recommendation\n")
            if res['patterns'] and any(p['breakout'] for p in res['patterns']):
                 f.write("**🟢 STRONG BUY:** Confirmed pattern breakout.\n")
            elif res['trend_breakout']:
                 f.write("**🟢 BUY:** Trendline breakout confirmed.\n")
            else:
                 f.write("**⚪ NEUTRAL:** No clear setup.\n")
            
        print(f"✅ Report saved: {report_file}")

    # ========================================================================
    # MODE 4: GENERATE ISLAMIC LIST
    # ========================================================================

    def run_screen_islamic(self):
        """Mode 4: Generate Islamic List."""
        print("\n📜 Mode 4: Generate Islamic Stock List")
        print("=" * 60)
        
        try:
            stocks_file = self.find_latest_file("stocks_data.json")
            print(f"📖 Reading market data from: {stocks_file}")
        except FileNotFoundError:
            print("❌ No stocks_data.json found. Run Mode 1 (Collect All) first.")
            return
            
        with open(stocks_file, 'r', encoding='utf-8') as f:
            stocks = json.load(f)
            
        results = [self.analyze_shariah_compliance(s) for s in stocks]
        
        compliant = [r for r in results if r.status == ShariahStatus.COMPLIANT]
        
        outfile = os.path.join(self.output_dir, 'compliant_stocks.md')
        with open(outfile, 'w') as f:
            f.write("# ✅ Shariah Compliant Stocks\n\n")
            f.write(f"**Count:** {len(compliant)}\n\n")
            f.write("| Symbol | Name | Sector | Debt Ratio | Market Cap |\n")
            f.write("|---|---|---|---|---|\n")
            for r in compliant:
                debt = f"{r.debt_ratio:.2f}%" if r.debt_ratio else "N/A"
                mcap = f"{r.market_cap:,.0f}" if r.market_cap else "N/A"
                f.write(f"| {r.symbol} | {r.name} | {r.sector} | {debt} | {mcap} |\n")
                
        print(f"✅ Generated list with {len(compliant)} stocks: {outfile}")

    # ========================================================================
    # HELPERS
    # ========================================================================

    def analyze_shariah_compliance(self, stock):
        symbol = stock.get('symbol', 'UNKNOWN')
        sector = stock.get('Sector')
        total_debt = stock.get('TotalDebt')
        market_cap = stock.get('MarketCap')
        
        # Activity Check
        if symbol in self.KNOWN_LENDING_COMPANIES or sector in self.PROHIBITED_SECTORS:
            return StockAnalysis(symbol, "", sector, ShariahStatus.NON_COMPLIANT, None, "Prohibited", market_cap, total_debt)
            
        # Debt Check
        if total_debt and market_cap and market_cap > 0:
            debt_ratio = (total_debt / market_cap) * 100
            if debt_ratio > self.MAX_DEBT_RATIO:
                return StockAnalysis(symbol, "", sector, ShariahStatus.NON_COMPLIANT, debt_ratio, "High Debt", market_cap, total_debt)
            return StockAnalysis(symbol, "", sector, ShariahStatus.COMPLIANT, debt_ratio, "Pass", market_cap, total_debt)
            
        return StockAnalysis(symbol, "", sector, ShariahStatus.INSUFFICIENT_DATA, None, "No Data", market_cap, total_debt)

    def save_technical_report(self, results, filename):
        filepath = os.path.join(self.output_dir, filename)
        with open(filepath, 'w') as f:
            f.write("# 📊 Classical Technical Analysis Report\n\n")
            f.write("| Symbol | Price | Patterns | Trend Breakout | Recommendation |\n")
            f.write("|---|---|---|---|---|\n")
            for r in results:
                rec = "NEUTRAL"
                patterns_str = ", ".join([p['pattern'] for p in r['patterns']]) if r['patterns'] else "None"
                trend_str = "✅ Yes" if r['trend_breakout'] else "No"
                
                if r['patterns'] and any(p['breakout'] for p in r['patterns']):
                    rec = "STRONG BUY"
                elif r['trend_breakout']:
                    rec = "BUY"
                    
                f.write(f"| {r['symbol']} | {r['price']:.2f} | {patterns_str} | {trend_str} | {rec} |\n")
        print(f"✅ Report saved: {filepath}")

    def find_latest_file(self, filename):
        """Find file in the latest results directory."""
        fpath = os.path.join("results", "latest", filename)
        if os.path.exists(fpath):
            return fpath
        raise FileNotFoundError(f"File {filename} not found in results/latest. Run Mode 1 first.")

# ============================================================================
# MAIN
# ============================================================================

def interactive_menu():
    print("\n📊 Egyptian Stock Market Analyzer")
    print("1. Collect & Analyze ALL Market Stocks")
    print("2. Collect & Analyze Islamic Stocks Only")
    print("3. Collect & Analyze Specific Stock")
    print("4. Generate Islamic Stock List")
    print("0. Exit")
    
    choice = input("\nSelect mode (0-4): ").strip()
    analyzer = MarketAnalyzer()
    
    if choice == "1": analyzer.run_all_market()
    elif choice == "2": analyzer.run_islamic_analysis()
    elif choice == "3": 
        sym = input("Enter Symbol: ").strip().upper()
        analyzer.run_single_stock(sym)
    elif choice == "4": analyzer.run_screen_islamic()
    else: print("Bye!")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--all', action='store_true')
    parser.add_argument('--islamic-analysis', action='store_true')
    parser.add_argument('--single', type=str)
    parser.add_argument('--screen-islamic', action='store_true')
    
    args = parser.parse_args()
    
    if any([args.all, args.islamic_analysis, args.single, args.screen_islamic]):
        analyzer = MarketAnalyzer()
        if args.all: analyzer.run_all_market()
        elif args.islamic_analysis: analyzer.run_islamic_analysis()
        elif args.single: analyzer.run_single_stock(args.single)
        elif args.screen_islamic: analyzer.run_screen_islamic()
    else:
        interactive_menu()

if __name__ == "__main__":
    main()
