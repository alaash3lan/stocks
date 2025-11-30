#!/usr/bin/env python3
"""Quick test to verify JSON serialization works."""
import sys
sys.path.insert(0, '/home/alaa/work/obsidian/notes/alaa_notes/invest/sahm/crawler')

from market_analyzer import MarketAnalyzer

print("Testing Islamic Market Analysis...")
analyzer = MarketAnalyzer()

# Get just the first 3 stocks for quick test
import re
compliant_file = "results/latest/compliant_stocks.md"
symbols = []
with open(compliant_file, 'r') as f:
    for line in f:
        match = re.search(r'\|\s*(EGX:[A-Z0-9]+)\s*\|', line)
        if match:
            symbols.append(match.group(1))
            if len(symbols) >= 3:
                break

print(f"Testing with {len(symbols)} stocks: {symbols}")

analysis_results = []
for i, symbol in enumerate(symbols):
    print(f"  [{i+1}/{len(symbols)}] Analyzing {symbol}...", end="")
    res = analyzer.analyze_technical(symbol)
    if res:
        res['symbol'] = symbol
        analysis_results.append(res)
        print(" ✓")
    else:
        print(" ✗")

# Try to format and save
from output_formatter import OutputFormatter
from datetime import datetime
import os

today_date = datetime.now().strftime("%Y-%m-%d")
date_dir = os.path.join("results/latest", today_date)
os.makedirs(date_dir, exist_ok=True)

json_data = OutputFormatter.format_market_scan(analysis_results)
json_file = os.path.join(date_dir, "test_islamic_scan.json")

try:
    OutputFormatter.save_json(json_data, json_file)
    print(f"\n✅ SUCCESS! JSON saved to: {json_file}")
except Exception as e:
    print(f"\n❌ ERROR: {e}")
    import traceback
    traceback.print_exc()
