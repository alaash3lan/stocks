#!/usr/bin/env python3
"""
Strict Shariah Compliance Screening Tool for Egyptian Stocks
Criteria:
1. Activity-Based: 
   - Exclude prohibited sectors (banks, insurance, alcohol, etc.)
   - Exclude companies with lending activities (Consumer Finance, Microfinance) even if subsidiary.
2. Debt Ratio: Interest-bearing debt <= 30% of market cap
3. Interest Income: (Not fully available, but we exclude known lending revenue)

Outputs 3 files:
- compliant_stocks.md
- non_compliant_stocks.md
- unknown_stocks.md
"""

import json
from dataclasses import dataclass
from typing import List, Optional
from enum import Enum
import os
import datetime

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

class ShariahScreener:
    # Prohibited sectors
    PROHIBITED_SECTORS = {
         'Banking', 'Insurance', 'Tobacco', 'Alcohol', 'Gambling'
    }
    
    # Companies known to have lending activities (Microfinance, Consumer Finance, BNPL)
    # User explicitly requested to exclude these.
    KNOWN_LENDING_COMPANIES = {
        'EGX:FWRY', # Fawry (Microfinance, Consumer Finance)
        'EGX:EFIH', # e-finance (Lending activities via subsidiaries)
        'EGX:RAYA', # Raya (Aman for Financial Services)
        'EGX:CNFN', # Contact Financial (Core business is lending)
        'EGX:BTFH', # Beltone (Financial services)
        'EGX:CICH', # CI Capital (Financial services)
        'EGX:HRHO', # EFG Hermes (Valu, Financial services)
        'EGX:ADIB', 'EGX:COMI', 'EGX:HDBK', 'EGX:QNBA', 'EGX:SAUD', # Banks
        'EGX:VALU', # U Consumer Finance (if listed separately)
        'EGX:RKAZ', # Rekaz Financial (Microfinance, Factoring)
        'EGX:GMCI', # GMC Group (Financial Investments)
    }

    MAX_DEBT_RATIO = 30.0

    def __init__(self, data_file: str):
        with open(data_file, 'r', encoding='utf-8') as f:
            self.stocks = json.load(f)

    def is_prohibited_activity(self, stock: dict) -> tuple[bool, str]:
        symbol = stock.get('symbol')
        sector = stock.get('Sector')
        
        # Check hardcoded lending companies
        if symbol in self.KNOWN_LENDING_COMPANIES:
            return True, "Known lending/financial services activity"

        # Check sector
        if sector in self.PROHIBITED_SECTORS:
            return True, f"Prohibited sector: {sector}"
            
        return False, ""

    def calculate_debt_ratio(self, stock: dict) -> Optional[float]:
        total_debt = stock.get('TotalDebt')
        market_cap = stock.get('MarketCap')
        
        if total_debt is None or market_cap is None:
            return None
        if market_cap == 0:
            return None
            
        return (total_debt / market_cap) * 100

    def analyze_stock(self, stock: dict) -> StockAnalysis:
        symbol = stock.get('symbol', 'UNKNOWN')
        ticker_info = stock.get('TickerUniversal', {})
        name = ticker_info.get('description', ticker_info.get('name', 'Unknown'))
        sector = stock.get('Sector')
        market_cap = stock.get('MarketCap')
        total_debt = stock.get('TotalDebt')

        # 1. Activity Screening
        is_prohibited, reason = self.is_prohibited_activity(stock)
        if is_prohibited:
            return StockAnalysis(symbol, name, sector, ShariahStatus.NON_COMPLIANT, None, reason, market_cap, total_debt)

        # 2. Financial Screening
        debt_ratio = self.calculate_debt_ratio(stock)
        
        if debt_ratio is None:
            # Check if we have enough info to fail it anyway? No, if data is missing we can't be sure.
            return StockAnalysis(symbol, name, sector, ShariahStatus.INSUFFICIENT_DATA, None, "Missing Debt or Market Cap data", market_cap, total_debt)

        if debt_ratio > self.MAX_DEBT_RATIO:
            return StockAnalysis(symbol, name, sector, ShariahStatus.NON_COMPLIANT, debt_ratio, f"Debt ratio {debt_ratio:.2f}% > {self.MAX_DEBT_RATIO}%", market_cap, total_debt)

        return StockAnalysis(symbol, name, sector, ShariahStatus.COMPLIANT, debt_ratio, "Passes activity and debt screening", market_cap, total_debt)

    def screen_all(self) -> List[StockAnalysis]:
        return [self.analyze_stock(s) for s in self.stocks]

    def generate_files(self, results: List[StockAnalysis], output_dir: str):
        compliant = [r for r in results if r.status == ShariahStatus.COMPLIANT]
        non_compliant = [r for r in results if r.status == ShariahStatus.NON_COMPLIANT]
        unknown = [r for r in results if r.status == ShariahStatus.INSUFFICIENT_DATA]

        # Helper to write table
        def write_table(f, stocks, show_reason=False):
            f.write("| Symbol | Name | Sector | Debt Ratio | Market Cap (EGP) |")
            if show_reason: f.write(" Reason |")
            f.write("\n|---|---|---|---|---|")
            if show_reason: f.write("---|")
            f.write("\n")
            
            for r in sorted(stocks, key=lambda x: x.symbol):
                debt_str = f"{r.debt_ratio:.2f}%" if r.debt_ratio is not None else "N/A"
                mcap_str = f"{r.market_cap:,.0f}" if r.market_cap else "N/A"
                line = f"| {r.symbol} | {r.name} | {r.sector or 'N/A'} | {debt_str} | {mcap_str} |"
                if show_reason: line += f" {r.reasoning} |"
                f.write(line + "\n")

        # 1. Compliant
        with open(os.path.join(output_dir, 'compliant_stocks.md'), 'w') as f:
            f.write("# ✅ Shariah Compliant Stocks (Strict)\n\n")
            f.write(f"**Count:** {len(compliant)}\n\n")
            f.write("These companies pass the strict activity (no lending) and debt ratio (<= 30%) tests.\n\n")
            write_table(f, compliant)

        # 2. Non-Compliant
        with open(os.path.join(output_dir, 'non_compliant_stocks.md'), 'w') as f:
            f.write("# ❌ Non-Compliant Stocks\n\n")
            f.write(f"**Count:** {len(non_compliant)}\n\n")
            f.write("These companies failed due to prohibited activities (Finance, Lending) or high debt.\n\n")
            write_table(f, non_compliant, show_reason=True)

        # 3. Unknown
        with open(os.path.join(output_dir, 'unknown_stocks.md'), 'w') as f:
            f.write("# ⚠️ Unknown / Insufficient Data Stocks\n\n")
            f.write(f"**Count:** {len(unknown)}\n\n")
            f.write("These companies lack sufficient financial data (Total Debt or Market Cap) to verify compliance.\n\n")
            write_table(f, unknown, show_reason=True)

def main():
    date = datetime.datetime.now().strftime("%Y-%m-%d")
    stocks_file = os.path.join("results", "latest") + f"/stocks_data.json"
    screener = ShariahScreener(stocks_file)
    results = screener.screen_all()
    screener.generate_files(results, 'results/latest/')
    
    print(f"Compliant: {len([r for r in results if r.status == ShariahStatus.COMPLIANT])}")
    print(f"Non-Compliant: {len([r for r in results if r.status == ShariahStatus.NON_COMPLIANT])}")
    print(f"Unknown: {len([r for r in results if r.status == ShariahStatus.INSUFFICIENT_DATA])}")

if __name__ == "__main__":
    main()
