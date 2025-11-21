import requests

def search_yahoo(query):
    url = "https://query2.finance.yahoo.com/v1/finance/search"
    params = {
        "q": query,
        "quotesCount": 10,
        "newsCount": 0,
        "enableFuzzyQuery": False,
        "quotesQueryId": "tss_match_phrase_query"
    }
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }
    
    print(f"Searching for '{query}'...")
    try:
        response = requests.get(url, params=params, headers=headers, timeout=5)
        data = response.json()
        
        if "quotes" in data and data["quotes"]:
            for quote in data["quotes"]:
                symbol = quote.get("symbol")
                shortname = quote.get("shortname")
                exch = quote.get("exchange")
                print(f"  Found: {symbol} ({shortname}) on {exch}")
        else:
            print("  No results found.")
            
    except Exception as e:
        print(f"  Error: {e}")

queries = [
    "Qatar National Bank Alahli", 
    "QNB Alahli", 
    "A Capital Holding",
    "Utopia Real Estate"
]

for q in queries:
    search_yahoo(q)
