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

def inspect_category(category):
    print(f"--- Inspecting {category} ---")
    params = {"id": "stocks_market_movers.all_stocks", "version": "46",
             "columnset_id": category, "market": "egypt"}
    payload = {"lang": "en", "range": [0, 1]}
    
    try:
        response = requests.post(BASE_URL, params=params, headers=HEADERS,
                               data=json.dumps(payload))
        response.raise_for_status()
        data = response.json()
        
        if data.get("data"):
            columns_data = data.get("data")
            print("Available Columns:")
            for col in columns_data:
                print(f"- {col.get('id')} ({col.get('name', 'No Name')})")
        else:
            print("No data found.")
            
    except Exception as e:
        print(f"Error: {e}")

inspect_category("valuation")
inspect_category("incomeStatement")
