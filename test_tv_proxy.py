import requests
import datetime
import time

def test_tv_proxy(symbol):
    # Calculate timestamps for last 24 months
    end_time = int(time.time())
    start_time = int((datetime.datetime.now() - datetime.timedelta(days=730)).timestamp())
    
    url = "https://udf-proxy.tradingview.com/tv.js/history"
    params = {
        "symbol": symbol,
        "resolution": "D",
        "from": start_time,
        "to": end_time
    }
    
    print(f"Testing {symbol}...")
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if data.get("s") == "ok":
            count = len(data.get("t", []))
            print(f"  [SUCCESS] {symbol} found! ({count} records)")
            # print(data)
        else:
            print(f"  [FAIL] {symbol} - Status: {data.get('s')}")
            
    except Exception as e:
        print(f"  [ERROR] {symbol} - {e}")

tickers = ["EGX:QNBE", "EGX:TAQA", "EGX:ACAP", "EGX:COMI"]

for t in tickers:
    test_tv_proxy(t)
