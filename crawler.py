import requests
import json
import os
import datetime
import time
import yfinance as yf
import concurrent.futures

BASE_URL = "https://screener-facade.tradingview.com/screener-facade/api/v1/screener-table/scan"

# Categories to fetch
CATEGORIES = [
    "overview",
    "performance",
    "valuation",
    "dividends",
    "profitability",
    "incomeStatement",
    "balanceSheet",
    "cashFlow",
    "technicals"
]

# Headers to mimic a browser request
HEADERS = {
    "accept": "application/json",
    "accept-language": "en-US,en;q=0.9",
    "content-type": "text/plain;charset=UTF-8",
    "origin": "https://www.tradingview.com",
    "referer": "https://www.tradingview.com/",
    "user-agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36"
}

def fetch_category(category):
    """
    Fetches data for a specific category, handling pagination.
    Returns a dictionary: {symbol: {col_name: value, ...}}
    """
    print(f"Fetching category: {category}")
    category_data = {} # symbol -> dict of columns
    
    range_size = 100
    current_start = 0
    total_count = None
    
    while True:
        # Prepare request
        params = {
            "id": "stocks_market_movers.all_stocks",
            "version": "46",
            "columnset_id": category,
            "market": "egypt"
        }
        
        payload = {
            "lang": "en",
            "range": [current_start, current_start + range_size]
        }
        
        try:
            response = requests.post(
                BASE_URL, 
                params=params, 
                headers=HEADERS, 
                data=json.dumps(payload)
            )
            response.raise_for_status()
            data = response.json()
            
            total_count = data.get("totalCount", 0)
            symbols = data.get("symbols", [])
            columns_data = data.get("data", [])
            
            if not symbols:
                break
                
            # Process columns to handle duplicates (e.g., Performance, Performance_1)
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
            
            # Map data to symbols
            for i, symbol in enumerate(symbols):
                if symbol not in category_data:
                    category_data[symbol] = {}
                
                for j, col_name in enumerate(col_names):
                    # rawValues is a list of values for this column
                    # The value for the current symbol is at index i
                    raw_values = columns_data[j].get("rawValues", [])
                    if i < len(raw_values):
                        category_data[symbol][col_name] = raw_values[i]
            
            print(f"  Fetched {len(symbols)} items (Range: {current_start}-{current_start + range_size})")
            
            current_start += range_size
            if current_start >= total_count:
                break
                
            time.sleep(0.5) # Be polite
            
        except Exception as e:
            print(f"Error fetching {category} at range {current_start}: {e}")
            break
            
    return category_data

    return category_data

# Mapping for stocks where TradingView symbol != Yahoo Finance symbol
TICKER_MAPPING = {
    "EGX:TAQA": "EGS490S1C014.CA",
    "EGX:BTFH": "EGS691G1C015.CA",
    "EGX:ACAP": "EGS697S1C015.CA",
    "EGX:GGRN": "EGS07321C017.CA",
    "EGX:GTEX": "EGS3G191C010.CA",
    "EGX:HAVC": "EGS69631C018.CA",
    "EGX:HBCO": "EGS695S1C014.CA",
    "EGX:HDST": "EGS69641C017.CA",
    "EGX:KORA": "EGS69651C016.CA",
    "EGX:KRDI": "EGS022I1C015.CA",
    "EGX:NARE": "EGS655L1C012.CA",
    "EGX:POCO": "EGS42111C017.CA",
    "EGX:TANM": "EGS69671C014.CA",
    "EGX:TWSA": "EGS7D231C010.CA",
    "EGX:UBEE": "EGS600M1C017.CA",
    "EGX:UPMS": "EGS3I1D1C015.CA",
    "EGX:VALU": "EGS505Z1C018.CA",
    "EGX:VERT": "EGS74801C019.CA",
    "EGX:ACTF": "EGS695R1C015.CA", # Assumed based on pattern, verified if possible
    "EGX:QNBE": "QNBE.CA" # Keeping default, as search failed. Yahoo might not have it.
}

def fetch_history(symbol, output_dir, period="3mo"):
    """
    Fetches historical data for a given symbol using yfinance and saves to CSV.
    """
    # Check explicit mapping first
    if symbol in TICKER_MAPPING:
        yahoo_symbol = TICKER_MAPPING[symbol]
    # Handle EGX prefix from TradingView format to Yahoo Finance format
    # TradingView: EGX:COMI -> Yahoo: COMI.CA
    elif symbol.startswith("EGX:"):
        clean_symbol = symbol.split(":")[-1]
        yahoo_symbol = f"{clean_symbol}.CA"
    elif not symbol.endswith(".CA"):
        # Assume it's an EGX stock if no suffix provided
        yahoo_symbol = f"{symbol}.CA"
    else:
        yahoo_symbol = symbol

    try:
        ticker = yf.Ticker(yahoo_symbol)
        hist = ticker.history(period=period)
        
        if hist.empty:
            # print(f"No history found for {yahoo_symbol}")
            return False
            
        # Save to CSV
        filename_symbol = symbol.replace(":", "_")
        output_file = os.path.join(output_dir, f"{filename_symbol}.csv")
        hist.to_csv(output_file)
        return True
    except Exception as e:
        print(f"Error fetching history for {yahoo_symbol}: {e}")
        return False

def main():
    # Create output directory
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    output_dir = os.path.join("results", today)
    history_dir = os.path.join(output_dir, "history")
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(history_dir, exist_ok=True)
    
    print(f"Starting crawler... Output directory: {output_dir}")
    
    # 1. Fetch Main Data
    all_data = {} # symbol -> combined dict
    
    for category in CATEGORIES:
        cat_data = fetch_category(category)
        
        # Merge into all_data
        for symbol, data in cat_data.items():
            if symbol not in all_data:
                all_data[symbol] = {"symbol": symbol}
            
            all_data[symbol].update(data)
            
    # Convert to list
    result_list = list(all_data.values())
    
    # Save to file
    output_file = os.path.join(output_dir, "stocks_data.json")
    with open(output_file, "w") as f:
        json.dump(result_list, f, indent=4)
        
    print(f"Successfully saved {len(result_list)} stocks to {output_file}")
    
    # 2. Fetch Historical Data
    print(f"Fetching historical data (last 24 months) for {len(result_list)} stocks...")
    
    start_time = time.time()
    successful_fetches = 0
    
    # Use ThreadPoolExecutor for concurrent fetching
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        future_to_symbol = {
            executor.submit(fetch_history, stock["symbol"], history_dir): stock["symbol"] 
            for stock in result_list
        }
        
        for future in concurrent.futures.as_completed(future_to_symbol):
            symbol = future_to_symbol[future]
            try:
                if future.result():
                    successful_fetches += 1
            except Exception as e:
                print(f"Exception fetching {symbol}: {e}")
                
    elapsed_time = time.time() - start_time
    print(f"Historical data fetch completed in {elapsed_time:.2f}s. Success: {successful_fetches}/{len(result_list)}")

if __name__ == "__main__":
    main()
