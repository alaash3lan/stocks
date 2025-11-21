import yfinance as yf
import pandas as pd
import sys
import os

def fetch_history(symbol, period="1y"):
    """
    Fetches historical data for a given symbol using yfinance.
    
    Args:
        symbol: Stock symbol (e.g., "COMI.CA" or "EGX:COMI").
        period: Data period (e.g., "1mo", "1y", "5y", "max").
    
    Returns:
        DataFrame with historical data.
    """
    # Handle EGX prefix from TradingView format to Yahoo Finance format
    # TradingView: EGX:COMI -> Yahoo: COMI.CA
    if symbol.startswith("EGX:"):
        clean_symbol = symbol.split(":")[-1]
        yahoo_symbol = f"{clean_symbol}.CA"
    elif not symbol.endswith(".CA"):
        # Assume it's an EGX stock if no suffix provided
        yahoo_symbol = f"{symbol}.CA"
    else:
        yahoo_symbol = symbol

    print(f"Fetching history for {yahoo_symbol}...")
    try:
        ticker = yf.Ticker(yahoo_symbol)
        hist = ticker.history(period=period)
        
        if hist.empty:
            print(f"No data found for {yahoo_symbol}. Please check the symbol.")
            return None
            
        return hist
    except Exception as e:
        print(f"Error fetching data: {e}")
        return None

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python fetch_history.py <SYMBOL> [PERIOD]")
        print("Example: python fetch_history.py EGX:COMI 1y")
        sys.exit(1)
        
    input_symbol = sys.argv[1]
    period = sys.argv[2] if len(sys.argv) > 2 else "1y"
    
    data = fetch_history(input_symbol, period)
    
    if data is not None:
        print("\nLast 5 days of data:")
        print(data.tail())
        
        # Save to CSV
        # Create a 'history' directory if it doesn't exist
        output_dir = "history"
        os.makedirs(output_dir, exist_ok=True)
        
        # Clean symbol for filename
        filename_symbol = input_symbol.replace(":", "_").replace(".CA", "")
        output_file = os.path.join(output_dir, f"{filename_symbol}_history.csv")
        
        data.to_csv(output_file)
        print(f"\nData saved to {output_file}")
