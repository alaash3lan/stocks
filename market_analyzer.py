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
from datetime import datetime
import re
from dataclasses import dataclass
from typing import List, Optional, Dict, Any
from enum import Enum

import requests
import pandas as pd
import pandas_ta as ta
from tvDatafeed import TvDatafeed, Interval

# Import new modules
from classical_patterns import PatternRecognizer
from trendline_analysis import TrendlineAnalyzer
from output_formatter import OutputFormatter
from data_processor import DataProcessor
from cape_calculator import CAPECalculator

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

    def analyze_technical(self, symbol: str) -> Dict[str, Any]:
        """
        Perform technical analysis on a single stock using Tri-Strategy.
        Returns: Dict with price, patterns, trend signal, and volume status.
        """
        try:
            # Fetch data (Weekly)
            df = self.tv.get_hist(symbol=symbol, exchange="EGX", interval=Interval.in_daily, n_bars=1000)
            if df is None or df.empty:
                return None
                
            # Convert to weekly
            weekly_df = DataProcessor.prepare_weekly_data(df)
            if weekly_df is None or len(weekly_df) < 30:
                return None
            
            current_price = weekly_df['close'].iloc[-1]
            
            # Pattern Recognition (Tri-Strategy)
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
            
            # Determine Signals per Strategy
            
            # 1. Classical Signal
            classical_signal = "NEUTRAL"
            if classic_patterns:
                # Check if any pattern is a breakout
                breakouts = [p for p in classic_patterns if p.get('breakout', False)]
                if breakouts:
                    # Check direction
                    bullish = any('Bullish' in p['pattern'] or 'Cup' in p['pattern'] or 'Double Bottom' in p['pattern'] for p in breakouts)
                    bearish = any('Bearish' in p['pattern'] for p in breakouts)
                    indecision = any('Indecision' in p['pattern'] for p in breakouts)
                    
                    if bullish: classical_signal = "BUY"
                    elif bearish: classical_signal = "SELL"
                    elif indecision: classical_signal = "INDECISION"
            
            # 2. Continuation Signal
            continuation_signal = "NEUTRAL"
            if continuation_patterns:
                breakouts = [p for p in continuation_patterns if p.get('breakout', False)]
                if breakouts:
                    continuation_signal = "BUY" # Most continuation patterns here are bullish (Flags, Pennants)
            
            # 3. Trend Signal
            trend_verdict = "NEUTRAL"
            if trend_signal and trend_signal.get('signal'):
                trend_verdict = trend_signal['signal'] # BUY or SELL
                
            return {
                "price": current_price,
                "strategies": {
                    "classical": {
                        "signal": classical_signal,
                        "patterns": classic_patterns,
                        "confidence": "High" if volume_spike else "Medium"
                    },
                    "continuation": {
                        "signal": continuation_signal,
                        "patterns": continuation_patterns
                    },
                    "trend": {
                        "signal": trend_verdict,
                        "details": trend_signal
                    }
                },
                "advanced_indicators": {
                    "obv_divergence": obv_div,
                    "atr": atr_data,
                    "bollinger_squeeze": bb_squeeze
                },
                "volume_spike": volume_spike
            }
            
        except Exception as e:
            print(f"Error analyzing {symbol}: {e}")
            return None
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
        
        analysis_results = []
        for i, stock in enumerate(result_list):
            symbol = stock["symbol"]
            print(f"  [{i+1}/{len(result_list)}] Analyzing {symbol}...", end="")
            
            res = self.analyze_technical(symbol)
            if res:
                res['symbol'] = symbol # Ensure symbol is in result
                analysis_results.append(res)
                print(" ✓")
            else:
                print(" ✗")
            time.sleep(0.5)
            
        # Save Report
        today_date = datetime.now().strftime("%Y-%m-%d")
        date_dir = os.path.join(self.output_dir, today_date)
        os.makedirs(date_dir, exist_ok=True)
        
        # JSON Report
        json_data = OutputFormatter.format_market_scan(analysis_results)
        json_file = os.path.join(date_dir, "all_market_scan.json")
        OutputFormatter.save_json(json_data, json_file)
        
        # Markdown Summary
        md_file = os.path.join(date_dir, "all_market_scan.md")
        with open(md_file, 'w', encoding='utf-8') as f:
            f.write(f"# 🚀 Market Scan Report: {today_date}\n\n")
            f.write(f"**Total Analyzed:** {len(analysis_results)}\n")
            f.write(f"**Strong Buy:** {json_data['summary']['strong_buy_signals']}\n")
            f.write(f"**Buy:** {json_data['summary']['buy_signals']}\n")
            f.write(f"**Sell:** {sum(1 for r in json_data['detailed_results'] if r['signal'] == 'SELL')}\n")
            f.write(f"**Neutral:** {json_data['summary']['neutral']}\n\n")
            
            # Top Picks Section
            if json_data['top_picks']:
                f.write("## 🏆 Top Picks (Strong Buy)\n")
                f.write("| Rank | Symbol | Price | Signal | Reason | Target | Stop |\n")
                f.write("|---|---|---|---|---|---|---|\n")
                for p in json_data['top_picks']:
                    f.write(f"| {p['rank']} | {p['symbol']} | {p['price']} | {p['signal']} | {p['primary_reason']} | {p['target']} | {p['stop_loss']} |\n")
                f.write("\n")
            
            # Buy Signals Section
            buy_stocks = [r for r in json_data['detailed_results'] if r['signal'] == 'BUY']
            if buy_stocks:
                f.write("## 📈 Buy Signals\n")
                f.write("| Symbol | Price | Strategies | Volume |\n")
                f.write("|---|---|---|---|\n")
                for r in buy_stocks:
                    strategies = ", ".join(r['strategies_triggered']) if r['strategies_triggered'] else "None"
                    volume_icon = "🔥" if r['volume_spike'] else "📊"
                    f.write(f"| {r['symbol']} | {r['price']} | {strategies} | {volume_icon} |\n")
                f.write("\n")
            
            # Sell Signals Section
            sell_stocks = [r for r in json_data['detailed_results'] if r['signal'] == 'SELL']
            if sell_stocks:
                f.write("## 📉 Sell Signals (Avoid)\n")
                f.write("| Symbol | Price | Strategies | Volume |\n")
                f.write("|---|---|---|---|\n")
                for r in sell_stocks:
                    strategies = ", ".join(r['strategies_triggered']) if r['strategies_triggered'] else "None"
                    volume_icon = "🔥" if r['volume_spike'] else "📊"
                    f.write(f"| {r['symbol']} | {r['price']} | {strategies} | {volume_icon} |\n")
                f.write("\n")
            
            # Neutral Section (limit to first 20 for brevity)
            neutral_stocks = [r for r in json_data['detailed_results'] if r['signal'] == 'NEUTRAL']
            if neutral_stocks:
                f.write(f"## ⚪ Neutral (No Clear Signal) - Showing {min(20, len(neutral_stocks))} of {len(neutral_stocks)}\n")
                f.write("| Symbol | Price | Volume |\n")
                f.write("|---|---|---|\n")
                for r in neutral_stocks[:20]:
                    volume_icon = "🔥" if r['volume_spike'] else "📊"
                    f.write(f"| {r['symbol']} | {r['price']} | {volume_icon} |\n")
                f.write("\n")
            
            # Legend
            f.write("---\n")
            f.write("**Legend:**\n")
            f.write("- 🔥 = High Volume Spike\n")
            f.write("- 📊 = Normal Volume\n")
            f.write("- **Strategies:** Classic (Reversal), Continuation (Momentum), Trend (MA Crossover)\n")
                
        print(f"✅ Report saved to: {date_dir}")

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
        analysis_results = []
        for i, symbol in enumerate(symbols):
            print(f"  [{i+1}/{len(symbols)}] Analyzing {symbol}...", end="")
            
            res = self.analyze_technical(symbol)
            if res:
                res['symbol'] = symbol
                analysis_results.append(res)
                print(" ✓")
            else:
                print(" ✗")
            time.sleep(0.5)
            
        # Save Report
        today_date = datetime.now().strftime("%Y-%m-%d")
        date_dir = os.path.join(self.output_dir, today_date)
        os.makedirs(date_dir, exist_ok=True)
        
        # JSON Report
        json_data = OutputFormatter.format_market_scan(analysis_results)
        json_file = os.path.join(date_dir, "islamic_market_scan.json")
        OutputFormatter.save_json(json_data, json_file)
        
        # Markdown Summary
        md_file = os.path.join(date_dir, "islamic_market_scan.md")
        with open(md_file, 'w', encoding='utf-8') as f:
            f.write(f"# ☪️ Islamic Market Scan Report: {today_date}\n\n")
            f.write(f"**Total Analyzed:** {len(analysis_results)}\n")
            f.write(f"**Strong Buy:** {json_data['summary']['strong_buy_signals']}\n")
            f.write(f"**Buy:** {json_data['summary']['buy_signals']}\n")
            f.write(f"**Sell:** {sum(1 for r in json_data['detailed_results'] if r['signal'] == 'SELL')}\n")
            f.write(f"**Neutral:** {json_data['summary']['neutral']}\n\n")
            
            # Top Picks Section
            if json_data['top_picks']:
                f.write("## 🏆 Top Picks (Strong Buy)\n")
                f.write("| Rank | Symbol | Price | Signal | Reason | Target | Stop |\n")
                f.write("|---|---|---|---|---|---|---|\n")
                for p in json_data['top_picks']:
                    f.write(f"| {p['rank']} | {p['symbol']} | {p['price']} | {p['signal']} | {p['primary_reason']} | {p['target']} | {p['stop_loss']} |\n")
                f.write("\n")
            
            # Buy Signals Section
            buy_stocks = [r for r in json_data['detailed_results'] if r['signal'] == 'BUY']
            if buy_stocks:
                f.write("## 📈 Buy Signals\n")
                f.write("| Symbol | Price | Strategies | Volume |\n")
                f.write("|---|---|---|---|\n")
                for r in buy_stocks:
                    strategies = ", ".join(r['strategies_triggered']) if r['strategies_triggered'] else "None"
                    volume_icon = "🔥" if r['volume_spike'] else "📊"
                    f.write(f"| {r['symbol']} | {r['price']} | {strategies} | {volume_icon} |\n")
                f.write("\n")
            
            # Sell Signals Section
            sell_stocks = [r for r in json_data['detailed_results'] if r['signal'] == 'SELL']
            if sell_stocks:
                f.write("## 📉 Sell Signals (Avoid)\n")
                f.write("| Symbol | Price | Strategies | Volume |\n")
                f.write("|---|---|---|---|\n")
                for r in sell_stocks:
                    strategies = ", ".join(r['strategies_triggered']) if r['strategies_triggered'] else "None"
                    volume_icon = "🔥" if r['volume_spike'] else "📊"
                    f.write(f"| {r['symbol']} | {r['price']} | {strategies} | {volume_icon} |\n")
                f.write("\n")
            
            # Neutral Section
            neutral_stocks = [r for r in json_data['detailed_results'] if r['signal'] == 'NEUTRAL']
            if neutral_stocks:
                f.write("## ⚪ Neutral (No Clear Signal)\n")
                f.write("| Symbol | Price | Volume |\n")
                f.write("|---|---|---|\n")
                for r in neutral_stocks:
                    volume_icon = "🔥" if r['volume_spike'] else "📊"
                    f.write(f"| {r['symbol']} | {r['price']} | {volume_icon} |\n")
                f.write("\n")
            
            # Legend
            f.write("---\n")
            f.write("**Legend:**\n")
            f.write("- 🔥 = High Volume Spike\n")
            f.write("- 📊 = Normal Volume\n")
            f.write("- **Strategies:** Classic (Reversal), Continuation (Momentum), Trend (MA Crossover)\n")
                
        print(f"✅ Report saved to: {date_dir}")

    # ========================================================================
    # MODE 3: COLLECT & ANALYZE SPECIFIC STOCK
    # ========================================================================
    

    def run_single_stock(self, ticker: str):
        """Mode 3: Analyze Single Stock (Tri-Strategy)."""
        print(f"\n🔍 Mode 3: Analyzing Single Stock: {ticker}")
        print("=" * 60)
        
        res = self.analyze_technical(ticker)
        
        if not res:
            print(f"❌ Could not analyze {ticker} (insufficient data or error)")
            return

        # Fetch EPS data for CAPE calculation
        print("📊 Fetching EPS data...")
        income_data = self.fetch_category("incomeStatement")
        symbol_key = f"EGX:{ticker}" if ":" not in ticker else ticker
        eps = income_data.get(symbol_key, {}).get('EpsDiluted', None)
        
        # Calculate CAPE if EPS is available
        cape_data = None
        if eps and eps > 0:
            # Fetch daily data for CAPE calculation
            daily_df = self.tv.get_hist(symbol=ticker, exchange="EGX", interval=Interval.in_daily, n_bars=1500)
            if daily_df is not None and not daily_df.empty:
                cape_data = CAPECalculator.calculate_cape(
                    current_price=res['price'],
                    current_eps=eps,
                    daily_df=daily_df,
                    years=5
                )
                print(f"✅ CAPE calculated: {cape_data['cape']}")
        else:
            print("⚠️  EPS data not available, skipping CAPE calculation")

        # Create Date-Based Output Directory
        today_date = datetime.now().strftime("%Y-%m-%d")
        date_dir = os.path.join(self.output_dir, today_date)
        os.makedirs(date_dir, exist_ok=True)
        
        # Generate JSON Report (Tri-Strategy)
        json_data = OutputFormatter.format_tri_strategy_analysis(
            ticker, res['price'], 
            res['strategies'],
            res['volume_spike'],
            res.get('advanced_indicators', {})
        )
        json_file = os.path.join(date_dir, f"{ticker}_analysis.json")
        OutputFormatter.save_json(json_data, json_file)
        
        # Generate Detailed Markdown Report
        report_file = os.path.join(date_dir, f"{ticker}_analysis.md")
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(f"# 📊 {ticker} - Full Technical Analysis\n")
            f.write(f"**Date:** {today_date} | **Price:** {res['price']:.2f} | **Timeframe:** Weekly\n\n")
            
            # Valuation Section (CAPE)
            if cape_data:
                f.write("## 💰 Valuation Metrics\n")
                f.write(CAPECalculator.format_cape_report(cape_data))
                f.write("\n\n")
            
            # Final Consensus
            f.write("## 🎯 Final Consensus\n")
            consensus_icon = "🟢🟢" if json_data['final_consensus']['signal'] == "STRONG BUY" else "🟢" if json_data['final_consensus']['signal'] == "BUY" else "🔴" if json_data['final_consensus']['signal'] == "SELL" else "⚪"
            f.write(f"{consensus_icon} **{json_data['final_consensus']['signal']}** | Confidence: {json_data['final_consensus']['confidence']}\n")
            f.write(f"*{json_data['final_consensus']['reasoning']}*\n\n")
            
            # Strategy 1: Classical Patterns
            f.write("---\n## 📈 Strategy 1: Classical Patterns (Reversal)\n")
            classic = json_data['strategies']['classic_patterns']
            f.write(f"**Signal:** {classic['signal']} | **Action:** {classic['recommendation']['action']}\n")
            f.write(f"**Reasoning:** {classic['recommendation']['reasoning']}\n\n")
            if classic['patterns_detected']:
                f.write("**Detected Patterns:**\n")
                for p in classic['patterns_detected']:
                    breakout_icon = "✅" if p['breakout'] else "⏳"
                    f.write(f"- {breakout_icon} **{p['pattern']}** ({p['quality']}) - Target: {p['target']:.2f}, Stop: {p['stop_loss']:.2f}\n")
            else:
                f.write("*No classical patterns detected*\n")
            
            # Strategy 2: Continuation Patterns
            f.write("\n---\n## 🚀 Strategy 2: Continuation Patterns (Momentum)\n")
            cont = json_data['strategies']['continuation_patterns']
            f.write(f"**Signal:** {cont['signal']} | **Action:** {cont['recommendation']['action']}\n")
            f.write(f"**Reasoning:** {cont['recommendation']['reasoning']}\n\n")
            if cont['patterns_detected']:
                f.write("**Detected Patterns:**\n")
                for p in cont['patterns_detected']:
                    breakout_icon = "✅" if p['breakout'] else "⏳"
                    f.write(f"- {breakout_icon} **{p['pattern']}** ({p['quality']}) - Target: {p['target']:.2f}, Stop: {p['stop_loss']:.2f}\n")
            else:
                f.write("*No continuation patterns detected*\n")
            
            # Strategy 3: Trend Following
            f.write("\n---\n## 📊 Strategy 3: Trend Following (MA + ADX)\n")
            trend = json_data['strategies']['trend_following']
            f.write(f"**Signal:** {trend['signal']} | **Action:** {trend['recommendation']['action']}\n")
            f.write(f"**Reasoning:** {trend['recommendation']['reasoning']}\n\n")
            
            if trend['indicators'].get('indicators'):
                ind = trend['indicators']['indicators']
                f.write("**Moving Averages:**\n")
                f.write(f"- MA(10): {ind.get('ma_10', 0):.2f}\n")
                f.write(f"- MA(20): {ind.get('ma_20', 0):.2f}\n")
                f.write(f"- MA(50): {ind.get('ma_50', 0):.2f}\n\n")
                
                if 'adx' in ind:
                    f.write("**Directional Movement:**\n")
                    f.write(f"- ADX: {ind['adx']:.2f} ")
                    f.write("(Strong Trend ✅)\n" if ind['adx'] > 25 else "(Weak Trend)\n")
                    if 'plus_di' in ind:
                        f.write(f"- +DI: {ind['plus_di']:.2f}\n")
                        f.write(f"- -DI: {ind['minus_di']:.2f}\n")
            
            if trend['recommendation'].get('stop_loss'):
                f.write(f"\n**Stop Loss:** {trend['recommendation']['stop_loss']:.2f}\n")
            
            # Advanced Indicators
            f.write("\n---\n## 🔬 Advanced Indicators\n")
            adv = json_data['advanced_indicators']
            
            # ATR
            if adv.get('atr'):
                atr = adv['atr']
                f.write(f"**ATR (Volatility):** {atr['atr']:.2f}\n")
                f.write(f"- Dynamic Stop: {atr['stop_loss']:.2f}\n")
                f.write(f"- Target (2:1 R:R): {atr['target']:.2f}\n\n")
            
            # OBV Divergence
            if adv.get('obv_divergence'):
                obv = adv['obv_divergence']
                obv_icon = "📈" if obv['signal'] == "Hidden Accumulation" else "📉"
                f.write(f"{obv_icon} **OBV Divergence:** {obv['signal']}\n\n")
            else:
                f.write("**OBV:** No divergence detected\n\n")
            
            # Bollinger Squeeze
            if adv.get('bollinger_squeeze'):
                f.write("⚠️ **Bollinger Squeeze:** Active (Breakout imminent!)\n\n")
            else:
                f.write("**Bollinger Bands:** Normal width\n\n")
            
            # Volume
            f.write("---\n## 📊 Volume Analysis\n")
            vol_icon = "🔥" if json_data['volume_analysis']['volume_spike'] else "📊"
            f.write(f"{vol_icon} {json_data['volume_analysis']['explanation']}\n")
            
        print(f"✅ Reports saved to: {date_dir}")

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
        
        # Markdown Report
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
        
        # JSON Report
        json_data = OutputFormatter.format_shariah_screening(compliant)
        json_file = os.path.join(self.output_dir, 'compliant_stocks.json')
        OutputFormatter.save_json(json_data, json_file)
                
        print(f"✅ Generated lists: {outfile} & {json_file}")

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
