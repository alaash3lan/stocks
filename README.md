# Egyptian Stock Market Analyzer

A comprehensive technical analysis system for the Egyptian stock market with Shariah compliance screening.

## 📁 Project Structure

```
crawler/
├── src/                      # Core application code
│   ├── analysis/            # Pattern recognition & analysis
│   ├── processing/          # Data processing & formatting
│   ├── screening/           # Shariah screening logic
│   └── main/                # Main application scripts
├── data/                    # Data files (stocks, compliant lists)
├── results/                 # Analysis outputs
│   ├── market_scans/       # Market-wide scans (dated)
│   ├── single_stocks/      # Individual stock analysis (dated)
│   ├── period_tests/       # Period backtests
│   └── backtests/          # Historical backtests
├── tests/                   # Test scripts
├── scripts/                 # Utility & debug scripts
├── docs/                    # Documentation
└── web/                     # Web interface assets
```

## 🚀 Quick Start

### Run Market Analyzer

```bash
# Analyze all market stocks
./venv/bin/python market_analyzer.py --all

# Analyze Islamic-compliant stocks only
./venv/bin/python market_analyzer.py --islamic-analysis

# Analyze specific stock
./venv/bin/python market_analyzer.py --single MEPA

# Generate Islamic compliance list
./venv/bin/python market_analyzer.py --screen-islamic

# Interactive menu
./venv/bin/python market_analyzer.py
```

### Run Period Testing

```bash
# Test a stock over a specific period
./venv/bin/python test_period.py --single MEPA --start-date 2025-07-01
```

## 📊 Output Locations

- **Market Scans**: `results/market_scans/YYYY-MM-DD/`
- **Single Stock Analysis**: `results/single_stocks/YYYY-MM-DD/`
- **Period Tests**: `results/period_tests/`
- **Data Files**: `data/` (stocks_data.json, compliant_stocks.md, etc.)

## 🔍 Features

### Technical Analysis

- **Tri-Strategy System**: Classic patterns, Continuation patterns, Trend following
- **20+ Chart Patterns**: Cup & Handle, Head & Shoulders, Rectangles, Flags, etc.
- **Advanced Indicators**: OBV divergence, ATR stops, Bollinger squeeze

### Shariah Screening

- Sector filtering (excludes Banking, Insurance, Gambling, etc.)
- Debt ratio analysis (max 30%)
- Comprehensive compliance reports

### Valuation

- CAPE ratio calculation
- Historical EPS analysis
- Fair value estimation

## 📚 Documentation

See `docs/` folder for:

- `README.md` - This file
- `agent.md` - AI agent personality
- `classic_charting.md` - Pattern definitions
- `columns.json` - Data column mapping

## 🛠️ Development

- **Core Logic**: `src/analysis/classical_patterns.py`
- **Main App**: `src/main/market_analyzer.py`
- **Tests**: `tests/`
- **Scripts**: `scripts/`

## 📝 License

Private project for Egyptian stock market analysis.
