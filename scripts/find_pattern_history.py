
import pandas as pd
import pandas_ta as ta
from tvDatafeed import TvDatafeed, Interval
from classical_patterns import PatternRecognizer
from data_processor import DataProcessor
import time

# List of major EGX stocks to scan
STOCKS = [
    "EGX:COMI", "EGX:HRHO", "EGX:SWDY", "EGX:ESRS", "EGX:ETEL",
    "EGX:FWRY", "EGX:ABUK", "EGX:AMOC", "EGX:EKHO", "EGX:TMGH",
    "EGX:HELI", "EGX:ORAS", "EGX:MFPC", "EGX:SKPC", "EGX:ISPH",
    "EGX:CIEB", "EGX:ADIB", "EGX:HDBK", "EGX:QNBA", "EGX:SAUD"
]

def scan_history_for_pattern(ticker):
    print(f"Scanning {ticker}...")
    tv = TvDatafeed()
    
    # Fetch 5 years of daily data
    try:
        symbol = ticker.split(":")[1] if ":" in ticker else ticker
        df = tv.get_hist(symbol=symbol, exchange="EGX", interval=Interval.in_daily, n_bars=1500)
    except Exception as e:
        print(f"  Error fetching data: {e}")
        return

    if df is None or df.empty:
        print("  No data found.")
        return

    # Convert to weekly
    weekly_df = DataProcessor.prepare_weekly_data(df)
    if weekly_df is None or len(weekly_df) < 50:
        print("  Insufficient weekly data.")
        return

    # Sliding window to simulate historical detection
    # We need at least 50 bars for pattern detection
    found = False
    for i in range(50, len(weekly_df)):
        window = weekly_df.iloc[:i+1] # Simulate being at time 'i'
        
        recognizer = PatternRecognizer(window)
        pattern = recognizer.detect_inverse_head_and_shoulders()
        
        if pattern:
            date = window.index[-1].strftime("%Y-%m-%d")
            print(f"  ✅ FOUND! {ticker} on {date}")
            print(f"     Target: {pattern['target']:.2f}, Stop: {pattern['stop']:.2f}")
            found = True
            # Skip ahead a bit to avoid duplicate reports for same pattern
            # i += 5 
            
    if not found:
        print("  No pattern found.")

print("🚀 Starting Historical Scan for Inverse Head & Shoulders...")
for stock in STOCKS:
    scan_history_for_pattern(stock)
    time.sleep(1)
