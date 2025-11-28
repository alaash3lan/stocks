#!/usr/bin/env python3
"""Quick test script to verify continuation patterns work on SWDY"""

import pandas as pd
from tvDatafeed import TvDatafeed, Interval
from classical_patterns import PatternRecognizer
from data_processor import DataProcessor
from output_formatter import OutputFormatter

# Test on SWDY at a known date
TEST_SYMBOL = "SWDY"
TEST_DATE = "2024-08-15"  # During strong uptrend

tv = TvDatafeed()
print(f"Testing {TEST_SYMBOL} on {TEST_DATE}...")

# Fetch data
df = tv.get_hist(symbol=TEST_SYMBOL, exchange="EGX", interval=Interval.in_daily, n_bars=600)

# Use DataProcessor to get weekly data up to test date
weekly_df = DataProcessor.prepare_weekly_data(df, end_date=TEST_DATE)

if weekly_df is None:
    print("ERROR: Could not prepare weekly data")
    exit(1)

# Analyze patterns
recognizer = PatternRecognizer(weekly_df)
classic_patterns = recognizer.analyze_classic()
continuation_patterns = recognizer.analyze_continuation()

print("\n" + "="*60)
print(f"CLASSIC PATTERNS: {len(classic_patterns)} found")
for p in classic_patterns:
    print(f"  - {p['pattern']} (Breakout: {p['breakout']})")

print(f"\nCONTINUATION PATTERNS: {len(continuation_patterns)} found")
for p in continuation_patterns:
    print(f"  - {p['pattern']} (Breakout: {p['breakout']})")
    if 'pole_height' in p:
        print(f"    Pole Height: {p['pole_height']:.2f}")
    print(f"    Target: {p.get('target', 'N/A'):.2f} | Stop: {p.get('stop', 'N/A'):.2f}")

# Test dual-strategy formatter
current_price = weekly_df['close'].iloc[-1]
volume_spike = True  # Assume for testing

result = OutputFormatter.format_dual_strategy_analysis(
    symbol=f"EGX:{TEST_SYMBOL}",
    price=current_price,
    classic_patterns=classic_patterns,
    continuation_patterns=continuation_patterns,
    volume_spike=volume_spike
)

print("\n" + "="*60)
print("FINAL RECOMMENDATION:")
print(f"  Signal: {result['final_recommendation']['primary_signal']}")
print(f"  Source: {result['final_recommendation']['source']}")
print(f"  Notes: {result['final_recommendation']['notes']}")

print("\n✅ Test Complete!")
