# Egyptian Stock Market Dataset Documentation

## Overview

This dataset contains a comprehensive snapshot of the Egyptian stock market (EGX), crawled from TradingView. It provides a wide range of financial metrics, technical indicators, and company information for all listed stocks.

## Purpose

The data is intended to be used for investment analysis, identifying market trends, and training AI models to spot potential investment opportunities based on fundamental and technical factors.

## Data Structure

The data is stored in a JSON file (`stocks_data.json`) as a list of objects. Each object represents a single stock and contains key-value pairs corresponding to various metrics.

### File Format

- **Format**: JSON
- **Structure**: List of Dictionaries `[{stock_1}, {stock_2}, ...]`
- **Key Identifier**: `symbol` (e.g., "EGX:ORAS")

## Data Categories

The dataset covers the following main categories:

### 1. General Information

- **Symbol**: The stock ticker (e.g., "ORAS", "COMI").
- **Description**: Full company name.
- **Sector**: The industrial sector the company belongs to.
- **Market Cap**: Total market value of the company's outstanding shares.

### 2. Price & Performance

- **Price**: Current stock price.
- **Change**: Percentage change in price (usually daily).
- **Performance**: Historical performance metrics for various timeframes (1W, 1M, 3M, 6M, YTD, 1Y, 5Y, All Time).
- **Volatility**: Measure of price stability over 1W and 1M periods.

### 3. Valuation Metrics

- **P/E (Price-to-Earnings)**: Ratio of current price to earnings per share.
- **P/S (Price-to-Sales)**: Ratio of current price to revenue per share.
- **P/B (Price-to-Book)**: Ratio of current price to book value per share.
- **EV/EBITDA**: Enterprise Value to Earnings Before Interest, Taxes, Depreciation, and Amortization.
- **Yield**: Dividend yield percentage.

### 4. Financial Health (Fundamentals)

- **EPS (Earnings Per Share)**: Net income divided by outstanding shares.
- **Margins**: Gross Margin, Operating Margin, Net Margin.
- **Returns**: Return on Assets (ROA), Return on Equity (ROE), Return on Invested Capital (ROIC).
- **Ratios**: Current Ratio, Quick Ratio, Debt-to-Equity Ratio.
- **Income Statement**: Revenue, Net Income, EBITDA.
- **Balance Sheet**: Total Assets, Total Liabilities, Total Debt, Cash on Hand.
- **Cash Flow**: Operating, Investing, and Financing Cash Flows, Free Cash Flow (FCF).

### 5. Technical Indicators

- **Oscillators**: RSI (Relative Strength Index), Stochastic %K & %D, CCI (Commodity Channel Index), Momentum, MACD (Moving Average Convergence Divergence).
- **Ratings**: Technical Rating (Buy/Sell signals), Moving Average Rating.

### 6. Historical Data

The crawler now fetches approximately 2 years (500 trading days) of historical price action data for each stock using `tvDatafeed`.

- **Location**: `results/YYYY-MM-DD/history/{symbol}.csv` (e.g., `history/EGX_COMI.csv`)
- **Format**: CSV
- **Columns**: datetime, symbol, open, high, low, close, volume.
- **Note**: Dividends and Stock Splits are not included in this dataset.

## Column Mapping

For a precise mapping of the JSON keys to their human-readable descriptions, refer to the `columns.json` file. This file provides the schema definition for the dataset.

## Usage Notes

- **Currency**: Most monetary values are in EGP (Egyptian Pounds), unless otherwise noted.
- **Timeframe**: The data represents a snapshot at the time of crawling.
- **Suffixes**: Some keys have suffixes like `_1`, `_2` (e.g., `Performance`, `Performance_1`). These represent different time intervals as defined in `columns.json`.
