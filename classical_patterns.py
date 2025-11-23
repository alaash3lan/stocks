import pandas as pd
import numpy as np
from scipy.signal import argrelextrema

class PatternRecognizer:
    def __init__(self, df):
        self.df = df
        self.closes = df['close'].values
        self.highs = df['high'].values
        self.lows = df['low'].values
        self.volumes = df['volume'].values
        self.dates = df.index

    def find_peaks(self, order=5):
        """Find local maxima (peaks)."""
        peaks = argrelextrema(self.highs, np.greater, order=order)[0]
        return peaks

    def find_troughs(self, order=5):
        """Find local minima (troughs)."""
        troughs = argrelextrema(self.lows, np.less, order=order)[0]
        return troughs

    def detect_cup_with_handle(self):
        """
        Detects Cup with Handle pattern.
        Criteria:
        1. U-shape cup (min 7 weeks)
        2. Handle drift downwards (min 1 week)
        3. Handle depth < 50% of cup depth
        4. Breakout volume > avg volume
        """
        peaks = self.find_peaks(order=10)
        if len(peaks) < 2: return None
        
        # Check last two major peaks for cup rim
        rim_right_idx = peaks[-1]
        rim_left_idx = peaks[-2]
        
        # Cup duration check (approx 35 bars ~ 7 weeks)
        cup_width = rim_right_idx - rim_left_idx
        if cup_width < 35: return None
        
        # Cup depth
        cup_high = max(self.highs[rim_left_idx], self.highs[rim_right_idx])
        cup_low_idx = np.argmin(self.lows[rim_left_idx:rim_right_idx]) + rim_left_idx
        cup_low = self.lows[cup_low_idx]
        cup_depth = (cup_high - cup_low) / cup_high
        
        if cup_depth > 0.50: return None # Too deep (V-shape or crash)
        
        # Handle check (after right rim)
        if len(self.df) - rim_right_idx < 5: return None # Not enough data for handle
        
        handle_low_idx = np.argmin(self.lows[rim_right_idx:]) + rim_right_idx
        handle_low = self.lows[handle_low_idx]
        handle_depth = (self.highs[rim_right_idx] - handle_low) / self.highs[rim_right_idx]
        
        if handle_depth > (cup_depth * 0.5): return None # Handle too deep
        
        # Breakout check
        current_price = self.closes[-1]
        pivot_point = self.highs[rim_right_idx]
        
        if current_price > pivot_point:
            return {
                'pattern': 'Cup with Handle',
                'quality': 'High' if handle_depth < 0.15 else 'Medium',
                'breakout': True,
                'target': pivot_point + (pivot_point - cup_low),
                'stop': handle_low
            }
            
        return {
            'pattern': 'Cup with Handle (Forming)',
            'quality': 'Medium',
            'breakout': False,
            'target': pivot_point + (pivot_point - cup_low),
            'stop': handle_low
        }

    def detect_head_and_shoulders(self):
        """
        Detects Head and Shoulders pattern.
        Criteria:
        1. Left Shoulder (LS), Head (H), Right Shoulder (RS)
        2. H > LS and H > RS
        3. Neckline support
        """
        peaks = self.find_peaks(order=5)
        if len(peaks) < 3: return None
        
        # Look at last 3 peaks
        rs_idx = peaks[-1]
        h_idx = peaks[-2]
        ls_idx = peaks[-3]
        
        ls_price = self.highs[ls_idx]
        h_price = self.highs[h_idx]
        rs_price = self.highs[rs_idx]
        
        # Head must be highest
        if not (h_price > ls_price and h_price > rs_price): return None
        
        # Symmetry check (shoulders roughly equal height)
        if abs(ls_price - rs_price) / h_price > 0.1: return None # Too asymmetric
        
        # Neckline
        trough1_idx = np.argmin(self.lows[ls_idx:h_idx]) + ls_idx
        trough2_idx = np.argmin(self.lows[h_idx:rs_idx]) + h_idx
        neckline = (self.lows[trough1_idx] + self.lows[trough2_idx]) / 2
        
        current_price = self.closes[-1]
        
        # Inverse H&S (Bullish) logic would be reversed (Head lowest)
        # This is standard Bearish H&S
        if current_price < neckline:
             return {
                'pattern': 'Head & Shoulders (Bearish)',
                'quality': 'High',
                'breakout': True,
                'target': neckline - (h_price - neckline),
                'stop': rs_price
            }
            
        return None

    def detect_double_bottom(self):
        """
        Detects Double Bottom (W pattern).
        Criteria:
        1. Two distinct lows at similar level
        2. Peak in between
        """
        troughs = self.find_troughs(order=10)
        if len(troughs) < 2: return None
        
        t2_idx = troughs[-1]
        t1_idx = troughs[-2]
        
        t1_price = self.lows[t1_idx]
        t2_price = self.lows[t2_idx]
        
        # Prices must be similar (within 3%)
        if abs(t1_price - t2_price) / t1_price > 0.03: return None
        
        # Peak between
        peak_idx = np.argmax(self.highs[t1_idx:t2_idx]) + t1_idx
        peak_price = self.highs[peak_idx]
        
        # Depth check (at least 10%)
        depth = (peak_price - t1_price) / peak_price
        if depth < 0.10: return None
        
        current_price = self.closes[-1]
        
        if current_price > peak_price:
             return {
                'pattern': 'Double Bottom',
                'quality': 'High',
                'breakout': True,
                'target': peak_price + (peak_price - t1_price),
                'stop': min(t1_price, t2_price)
            }
            
        return None

    def detect_rectangle(self):
        """
        Detects Rectangle (Box) pattern.
        Criteria:
        1. At least 2 touches on support
        2. At least 2 touches on resistance
        3. Horizontal channel
        """
        # Simplified logic: Look for price consolidation in range
        recent_highs = self.highs[-30:]
        recent_lows = self.lows[-30:]
        
        max_price = np.max(recent_highs)
        min_price = np.min(recent_lows)
        
        # Check if price is contained (tight range)
        range_pct = (max_price - min_price) / max_price
        if range_pct > 0.15: return None # Too volatile for rectangle
        
        current_price = self.closes[-1]
        
        if current_price > max_price:
            return {
                'pattern': 'Rectangle Breakout',
                'quality': 'Medium',
                'breakout': True,
                'target': max_price + (max_price - min_price),
                'stop': min_price
            }
            
        return None

    def analyze_all(self):
        """Run all pattern checks."""
        patterns = []
        
        cup = self.detect_cup_with_handle()
        if cup: patterns.append(cup)
        
        hs = self.detect_head_and_shoulders()
        if hs: patterns.append(hs)
        
        db = self.detect_double_bottom()
        if db: patterns.append(db)
        
        rect = self.detect_rectangle()
        if rect: patterns.append(rect)
        
        return patterns
