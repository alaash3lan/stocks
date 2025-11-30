#!/usr/bin/env python3
"""Regenerate Islamic market scan markdown from existing JSON."""
import json
from datetime import datetime

json_file = "results/latest/2025-11-24/islamic_market_scan.json"
md_file = "results/latest/2025-11-24/islamic_market_scan.md"

# Load JSON
with open(json_file, 'r') as f:
    json_data = json.load(f)

today_date = json_data['metadata']['scan_date']

# Generate enhanced markdown
with open(md_file, 'w', encoding='utf-8') as f:
    f.write(f"# ☪️ Islamic Market Scan Report: {today_date}\n\n")
    f.write(f"**Total Analyzed:** {json_data['metadata']['total_stocks_scanned']}\n")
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

print(f"✅ Enhanced markdown report saved to: {md_file}")
