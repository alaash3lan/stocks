
import pandas as pd
import numpy as np
from classical_patterns import PatternRecognizer

def create_inverse_hs_data():
    """
    Create synthetic data for Inverse Head and Shoulders.
    Must span at least 60 bars for minimum duration check.
    """
    prices = []
    
    # Initial downtrend (bars 0-14)
    for i in range(15):
        prices.append(100 - i)
    
    # Left Shoulder (bars 15-39) - trough at index 25
    prices.extend([84, 83, 82, 81, 80, 79, 78, 77, 76, 75])  # Down
    prices.append(74)  # LS minimum at index 25
    prices.extend([75, 76, 78, 80, 82, 84, 86, 88, 90, 92, 94, 96, 97, 98])  # Up to neckline
    
    # Head (bars 40-64) - trough at index  52 (lower than LS)
    prices.extend([96, 94, 92, 89, 86, 83, 80, 77, 74, 71, 69, 67])  # Down
    prices.append(65)  # HEAD minimum at index 52
    prices.extend([67, 69, 72, 75, 78, 81, 84, 87, 90, 93, 96, 98])  # Up to neckline
    
    # Right Shoulder (bars 65-104) - trough at 73 (higher than HEAD 65, similar to LS 74)
    prices.extend([96, 94, 92, 89, 86, 83, 81, 79, 77, 76, 75])  # Down
    prices.append(73)  # RS minimum at index 76 (65+11)
    prices.extend([74, 76, 78, 81, 84, 87, 90, 93, 96, 98, 99, 100, 101, 102, 103, 104, 105])  # Up and breakout
    # Add 10 more bars to ensure duration: 76-25=51, need more
    for _ in range(11):
        prices.append(105)
    
    # Post-breakout (bars 85+)
    for i in range(15):
        prices.append(102 + i * 0.5)
    
    # Create DataFrame
    df = pd.DataFrame({
        'open': prices,
        'close': prices,
        'high': [p + 2 for p in prices],
        'low': [p - 2 for p in prices],
        'volume': [1000] * len(prices)
    })
    
    return df

def test_synthetic_pattern():
    print("🧪 Testing Synthetic Inverse Head & Shoulders...")
    df = create_inverse_hs_data()
    
    recognizer = PatternRecognizer(df)
    pattern = recognizer.detect_inverse_head_and_shoulders()
    
    if pattern:
        print("✅ SUCCESS! Pattern Detected:")
        print(f"   Pattern: {pattern['pattern']}")
        print(f"   Target: {pattern['target']:.2f}")
        print(f"   Stop: {pattern['stop']:.2f}")
    else:
        print("❌ FAILED! Pattern NOT Detected.")
        # Debug info
        troughs = recognizer.find_troughs(order=5)
        print(f"   Troughs found at indices: {troughs}")
        if len(troughs) >= 3:
            print(f"   Trough prices: {[df['low'].iloc[i] for i in troughs]}")

if __name__ == "__main__":
    test_synthetic_pattern()
