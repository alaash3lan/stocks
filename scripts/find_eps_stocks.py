import requests
import json

BASE_URL = "https://screener-facade.tradingview.com/screener-facade/api/v1/screener-table/scan"
HEADERS = {
    "accept": "application/json",
    "accept-language": "en-US,en;q=0.9",
    "content-type": "text/plain;charset=UTF-8",
    "origin": "https://www.tradingview.com",
    "referer": "https://www.tradingview.com/",
    "user-agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
}

print("Fetching stocks with EPS data...")
params = {"id": "stocks_market_movers.all_stocks", "version": "46",
         "columnset_id": "incomeStatement", "market": "egypt"}
payload = {"lang": "en", "range": [0, 100]}

try:
    response = requests.post(BASE_URL, params=params, headers=HEADERS,
                           data=json.dumps(payload))
    response.raise_for_status()
    data = response.json()
    
    symbols = data.get("symbols", [])
    columns_data = data.get("data", [])
    
    # Find EpsDiluted column
    eps_col_idx = None
    for i, col in enumerate(columns_data):
        if col.get('id') == 'EpsDiluted':
            eps_col_idx = i
            break
    
    if eps_col_idx is None:
        print("EpsDiluted column not found!")
    else:
        eps_values = columns_data[eps_col_idx].get('rawValues', [])
        
        print(f"\nStocks with EPS data (out of {len(symbols)} total):")
        count = 0
        for i, sym in enumerate(symbols):
            if i < len(eps_values) and eps_values[i] is not None and eps_values[i] > 0:
                print(f"  {sym}: EPS = {eps_values[i]:.4f}")
                count += 1
                if count >= 10:  # Show first 10
                    break
        
        print(f"\nTotal stocks with EPS: {sum(1 for v in eps_values if v is not None and v > 0)}")
                
except Exception as e:
    print(f"Error: {e}")
