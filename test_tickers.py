import yfinance as yf

tickers_to_test = {
    "QNBE": ["QNBE.CA", "QNBA.CA", "QNB.CA"],
    "TAQA": ["TAQA.CA", "TAQA.EG"],
    "BTFH": ["BTFH.CA", "BTF.CA"],
    "ACAP": ["ACAP.CA", "AMOC.CA"], # Just guessing alternatives
}

for name, variations in tickers_to_test.items():
    print(f"Testing {name}...")
    for ticker in variations:
        try:
            t = yf.Ticker(ticker)
            hist = t.history(period="1mo")
            if not hist.empty:
                print(f"  [SUCCESS] {ticker} found! ({len(hist)} records)")
            else:
                print(f"  [FAIL] {ticker} - No data")
        except Exception as e:
            print(f"  [ERROR] {ticker} - {e}")
