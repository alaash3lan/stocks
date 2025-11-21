import os
import pandas as pd
import json
import glob

def verify_history(results_dir):
    history_dir = os.path.join(results_dir, "history")
    stocks_file = os.path.join(results_dir, "stocks_data.json")
    
    if not os.path.exists(stocks_file):
        print(f"Error: {stocks_file} not found.")
        return

    # Load expected symbols
    with open(stocks_file, 'r') as f:
        stocks_data = json.load(f)
        expected_symbols = {s['symbol'].replace(':', '_') for s in stocks_data}
        
    print(f"Total expected stocks: {len(expected_symbols)}")
    
    # Scan history files
    csv_files = glob.glob(os.path.join(history_dir, "*.csv"))
    found_symbols = {os.path.basename(f).replace('.csv', '') for f in csv_files}
    
    print(f"Total history files found: {len(found_symbols)}")
    
    # Check for missing
    missing = expected_symbols - found_symbols
    if missing:
        print(f"\nMissing History ({len(missing)}):")
        for s in sorted(missing):
            print(f" - {s}")
    else:
        print("\nNo missing history files.")
        
    # Check for data quality (empty or short files)
    print("\nData Quality Check:")
    short_files = []
    for f in csv_files:
        try:
            df = pd.read_csv(f)
            if len(df) < 10:
                short_files.append((os.path.basename(f), len(df)))
        except Exception as e:
            print(f"Error reading {f}: {e}")
            
    if short_files:
        print(f"Found {len(short_files)} files with < 10 rows:")
        for name, count in sorted(short_files, key=lambda x: x[1]):
            print(f" - {name}: {count} rows")
    else:
        print("All files have sufficient data (>= 10 rows).")

if __name__ == "__main__":
    # Assuming run from crawler directory, pointing to today's results
    # You might want to make this argument based
    import datetime
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    results_path = f"results/{today}"
    
    if os.path.exists(results_path):
        print(f"Verifying results for {results_path}...")
        verify_history(results_path)
    else:
        print(f"Directory {results_path} not found. Please check the date.")
