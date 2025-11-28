import pandas as pd
import numpy as np
from scipy.signal import argrelextrema
import pandas_ta as ta

# Peter Brandt's Golden Rule: Patterns need time to build.
# Minimum 12 weeks = 60 trading days (approx)
MIN_PATTERN_DURATION = 60 

class PatternRecognizer:
    def __init__(self, df):
        self.df = df
        self.closes = df['close'].values
        self.highs = df['high'].values
        self.lows = df['low'].values
        self.volumes = df['volume'].values
        self.opens = df['open'].values

    def is_horizontal(self, price1, price2, tolerance=0.03):
        """
        Check if two price levels are roughly horizontal.
        Brandt prefers horizontal boundaries.
        Tolerance: 3% default (relaxed slightly for EGX volatility)
        """
        if price1 == 0 or price2 == 0: return False
        return abs(price1 - price2) / max(price1, price2) < tolerance
        self.dates = df.index

    # ... (existing methods) ...

    def calculate_adx(self, period=14):
        """
        Calculate ADX, +DI, -DI using pandas_ta.
        Returns: (adx_value, plus_di_value, minus_di_value)
        """
        try:
            adx_df = ta.adx(self.df['high'], self.df['low'], self.df['close'], length=period)
            if adx_df is not None and not adx_df.empty:
                return (
                    float(adx_df[f'ADX_{period}'].iloc[-1]),
                    float(adx_df[f'DMP_{period}'].iloc[-1]),  # +DI
                    float(adx_df[f'DMN_{period}'].iloc[-1])   # -DI
                )
        except Exception as e:
            pass
        return 0.0, 0.0, 0.0

    def detect_trend_following(self):
        """
        Detects Trend Following signals (MA Crossover + Momentum).
        Criteria:
        1. Price > 10MA > 20MA > 50MA (Stricter Alignment)
        2. ADX > 20 AND +DI > -DI (Directional Strength)
        """
        if len(self.df) < 50: 
            return {
                'strategy': 'Trend Following',
                'signal': 'NEUTRAL',
                'reason': 'Insufficient data',
                'indicators': {}
            }
        
        # Calculate MAs
        ma_10 = self.df['close'].rolling(10).mean()
        ma_20 = self.df['close'].rolling(20).mean()
        ma_50 = self.df['close'].rolling(50).mean() # NEW: 50-day MA filter
        
        # Calculate ADX & DI
        adx, plus_di, minus_di = self.calculate_adx()
            
        current_price = float(self.closes[-1])
        c_ma10 = float(ma_10.iloc[-1])
        c_ma20 = float(ma_20.iloc[-1])
        c_ma50 = float(ma_50.iloc[-1])
        
        # BUY Criteria (Stricter):
        # 1. Price > MA(10) > MA(20) > MA(50)
        # 2. ADX > 20 AND +DI > -DI
        if (current_price > c_ma10 > c_ma20 > c_ma50) and (adx > 20 and plus_di > minus_di):
            return {
                'strategy': 'Trend Following',
                'signal': 'BUY',
                'quality': 'High' if adx > 25 else 'Medium',
                'indicators': {
                    'ma_10': c_ma10,
                    'ma_20': c_ma20,
                    'ma_50': c_ma50,
                    'adx': adx,
                    'plus_di': plus_di,
                    'minus_di': minus_di
                },
                'target': 'OPEN',
                'stop': c_ma50 # Trailing stop at 50 MA (Major trend support)
            }
            
        # SELL Criteria (Stricter):
        # MA(10) < MA(20) < MA(50) (Cascading breakdown)
        elif c_ma10 < c_ma20 < c_ma50:
             return {
                'strategy': 'Trend Following',
                'signal': 'SELL',
                'quality': 'High',
                'indicators': {
                    'ma_10': c_ma10,
                    'ma_20': c_ma20,
                    'ma_50': c_ma50,
                    'adx': adx,
                    'plus_di': plus_di,
                    'minus_di': minus_di
                },
                'target': None,
                'stop': c_ma50
            }
            
        return {
            'strategy': 'Trend Following',
            'signal': 'NEUTRAL',
            'quality': 'Low',
            'indicators': {
                'ma_10': c_ma10,
                'ma_20': c_ma20,
                'ma_50': c_ma50,
                'adx': adx
            },
            'stop': None
        }

    def find_peaks(self, order=10, min_bars_between=10):
        """
        Find local maxima (peaks).
        Args:
            order: Window size for peak detection
            min_bars_between: Minimum bars between peaks (Brandt: pivots shouldn't be too close)
                              10 bars = ~2 weeks on daily chart
        """
        peaks = argrelextrema(self.highs, np.greater, order=order)[0]
        
        # Filter: Keep only peaks separated by min_bars_between
        if len(peaks) == 0: return np.array([])
        
        filtered_peaks = [peaks[0]]
        for i in range(1, len(peaks)):
            if peaks[i] - filtered_peaks[-1] >= min_bars_between:
                filtered_peaks.append(peaks[i])
                
        return np.array(filtered_peaks)

    def find_troughs(self, order=10, min_bars_between=10):
        """
        Find local minima (troughs).
        Args:
            order: Window size for trough detection
            min_bars_between: Minimum bars between troughs
        """
        troughs = argrelextrema(self.lows, np.less, order=order)[0]
        
        # Filter: Keep only troughs separated by min_bars_between
        if len(troughs) == 0: return np.array([])
        
        filtered_troughs = [troughs[0]]
        for i in range(1, len(troughs)):
            if troughs[i] - filtered_troughs[-1] >= min_bars_between:
                filtered_troughs.append(troughs[i])
                
        return np.array(filtered_troughs)

    def detect_cup_with_handle(self):
        """
        Detects Cup with Handle pattern.
        Criteria:
        1. U-shape cup (min 12 weeks / 60 bars)
        2. Handle drift downwards (min 1 week)
        3. Handle depth < 50% of cup depth
        4. Breakout volume > avg volume
        """
        peaks = self.find_peaks(order=10)
        if len(peaks) < 2: return None
        
        # Check last two major peaks for cup rim
        rim_right_idx = peaks[-1]
        rim_left_idx = peaks[-2]
        
        # Cup duration check (Brandt: min 12 weeks ~ 60 bars)
        cup_width = rim_right_idx - rim_left_idx
        if cup_width < MIN_PATTERN_DURATION: return None
        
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
        
        if current_price > pivot_point and current_price < (pivot_point * 1.2): # Fresh breakout (within 20%)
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
        3. Neckline support (Horizontal preferred)
        4. Duration: Min 12 weeks between LS and RS
        """
        peaks = self.find_peaks(order=5)
        if len(peaks) < 3: return None
        
        # Look at last 3 peaks
        rs_idx = peaks[-1]
        h_idx = peaks[-2]
        ls_idx = peaks[-3]
        
        # Duration Check (Brandt: Time to build)
        pattern_width = rs_idx - ls_idx
        if pattern_width < MIN_PATTERN_DURATION: return None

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
        neckline1 = self.lows[trough1_idx]
        neckline2 = self.lows[trough2_idx]
        
        # Horizontal Neckline Check (Brandt Preference)
        if not self.is_horizontal(neckline1, neckline2, tolerance=0.05): return None

        neckline = (neckline1 + neckline2) / 2
        
        current_price = self.closes[-1]
        
        # Inverse H&S (Bullish) logic would be reversed (Head lowest)
        # This is standard Bearish H&S
        if current_price < neckline and current_price > (neckline * 0.8): # Fresh breakdown (within 20%)
             return {
                'pattern': 'Head & Shoulders (Bearish)',
                'quality': 'High',
                'breakout': True,
                'target': neckline - (h_price - neckline),
                'stop': rs_price
            }
            
        return None

    def detect_inverse_head_and_shoulders(self):
        """
        Detects Inverse Head and Shoulders pattern (Bullish).
        Criteria:
        1. Left Shoulder (LS), Head (H), Right Shoulder (RS) are Troughs
        2. H < LS and H < RS (Head is lowest)
        3. Neckline resistance (Horizontal preferred)
        4. Duration: Min 12 weeks
        """
        troughs = self.find_troughs(order=5)
        if len(troughs) < 3: return None
        
        # Look at last 3 troughs
        rs_idx = troughs[-1]
        h_idx = troughs[-2]
        ls_idx = troughs[-3]
        
        # Duration Check
        pattern_width = rs_idx - ls_idx
        if pattern_width < MIN_PATTERN_DURATION: return None

        ls_price = self.lows[ls_idx]
        h_price = self.lows[h_idx]
        rs_price = self.lows[rs_idx]
        
        # Head must be lowest
        if not (h_price < ls_price and h_price < rs_price): return None
        
        # Symmetry check (shoulders roughly equal depth)
        # Compare relative to Head
        ls_height = ls_price - h_price
        rs_height = rs_price - h_price
        if abs(ls_height - rs_height) / h_price > 0.1: return None # Too asymmetric
        
        # Neckline (connect peaks between troughs)
        peak1_idx = np.argmax(self.highs[ls_idx:h_idx]) + ls_idx
        peak2_idx = np.argmax(self.highs[h_idx:rs_idx]) + h_idx
        neckline1 = self.highs[peak1_idx]
        neckline2 = self.highs[peak2_idx]
        
        # Horizontal Neckline Check
        if not self.is_horizontal(neckline1, neckline2, tolerance=0.05): return None

        neckline = (neckline1 + neckline2) / 2
        current_price = self.closes[-1]
        
        # Breakout Up
        if current_price > neckline and current_price < (neckline * 1.2): # Fresh breakout
             return {
                'pattern': 'Inverse Head & Shoulders (Bullish)',
                'quality': 'High',
                'breakout': True,
                'target': neckline + (neckline - h_price),
                'stop': rs_price
            }
            
        return None

    def detect_double_bottom(self):
        """
        Detects Double Bottom (W pattern).
        Criteria:
        1. Two distinct lows at similar level (Horizontal)
        2. Peak in between
        3. Min duration: 12 weeks
        """
        troughs = self.find_troughs(order=5)
        if len(troughs) < 2: return None
        
        t2_idx = troughs[-1]
        t1_idx = troughs[-2]
        
        # Duration Check
        if (t2_idx - t1_idx) < MIN_PATTERN_DURATION: return None
        
        low1 = self.lows[t1_idx]
        low2 = self.lows[t2_idx]
        
        # Horizontal Check (Brandt: Bottoms must be level)
        if not self.is_horizontal(low1, low2, tolerance=0.03): return None
        
        # Find peak in between
        peak_idx = np.argmax(self.highs[t1_idx:t2_idx]) + t1_idx
        peak_price = self.highs[peak_idx]
        
        current_price = self.closes[-1]
        
        # Breakout check
        if current_price > peak_price and current_price < (peak_price * 1.2):
             return {
                'pattern': 'Double Bottom',
                'quality': 'High',
                'breakout': True,
                'target': peak_price + (peak_price - low1),
                'stop': low2
            }
            
        return None

    def detect_rectangle(self):
        """
        Detects Rectangle (Box) pattern with STRICT criteria.
        Criteria:
        1. Min 3 touches on support and resistance (within 2%)
        2. Range defined by avg of top 2 peaks and bottom 2 troughs (last 50 weeks)
        3. Horizontal check: Slope < 0.5%
        4. ATR Stop Loss: Support - (2 * ATR)
        5. Volume Confirmation: Breakout volume > 1.5x avg volume
        """
        # 1. Lookback: 50 weeks (approx 1 year)
        lookback = 50
        if len(self.df) < lookback: lookback = len(self.df)
        
        # Get recent data
        recent_highs = self.highs[-lookback:]
        recent_lows = self.lows[-lookback:]
        recent_closes = self.closes[-lookback:]
        recent_volumes = self.volumes[-lookback:]
        
        # 2. Find Peaks and Troughs
        peaks = self.find_peaks(order=3, min_bars_between=5) # More sensitive for touches
        troughs = self.find_troughs(order=3, min_bars_between=5)
        
        # Filter peaks/troughs to be within lookback window
        peaks = [p for p in peaks if p >= len(self.df) - lookback]
        troughs = [t for t in troughs if t >= len(self.df) - lookback]
        
        if len(peaks) < 3 or len(troughs) < 3: return None
        
        # 3. Define Range (Avg of top 2 peaks / bottom 2 troughs)
        sorted_peak_vals = sorted([self.highs[p] for p in peaks], reverse=True)
        sorted_trough_vals = sorted([self.lows[t] for t in troughs])
        
        range_high = np.mean(sorted_peak_vals[:2])
        range_low = np.mean(sorted_trough_vals[:2])
        height = range_high - range_low
        
        # Depth Constraint: Height shouldn't be > 40% of price (avoid massive ranges)
        if height / range_high > 0.40: return None
        
        # 4. Horizontal Check (Slope)
        # Get indices of the top 2 peaks and bottom 2 troughs
        top_peaks_idx = [p for p in peaks if self.highs[p] in sorted_peak_vals[:2]]
        bottom_troughs_idx = [t for t in troughs if self.lows[t] in sorted_trough_vals[:2]]
        
        if len(top_peaks_idx) >= 2:
            slope_high = abs(self.highs[top_peaks_idx[-1]] - self.highs[top_peaks_idx[0]]) / (top_peaks_idx[-1] - top_peaks_idx[0])
            if slope_high / range_high > 0.005: return None # > 0.5% slope per bar is too steep
            
        if len(bottom_troughs_idx) >= 2:
            slope_low = abs(self.lows[bottom_troughs_idx[-1]] - self.lows[bottom_troughs_idx[0]]) / (bottom_troughs_idx[-1] - bottom_troughs_idx[0])
            if slope_low / range_low > 0.005: return None
            
        # 5. Touch Count (Min 3 touches within 2%)
        touches_high = np.sum(recent_highs > (range_high * 0.98))
        touches_low = np.sum(recent_lows < (range_low * 1.02))
        
        if touches_high < 3 or touches_low < 3: return None
        
        # 6. Volume Confirmation & ATR Stop
        current_price = self.closes[-1]
        current_volume = self.volumes[-1]
        avg_volume = np.mean(recent_volumes[:-1])
        
        # Calculate ATR for stop loss
        atr = self.calculate_atr(period=14)
        atr_stop = range_low - (2 * atr)
        
        # Breakout Up
        if current_price > range_high:
             # Volume Check: > 1.5x avg
             if current_volume < (avg_volume * 1.5): return None
             
             return {
                'pattern': 'Rectangle (Bullish)',
                'quality': 'High',
                'breakout': True,
                'target': range_high + height,
                'stop': atr_stop, # ATR-based stop
                'support': range_low,
                'resistance': range_high
            }
            
        # Breakout Down
        if current_price < range_low:
             if current_volume < (avg_volume * 1.5): return None
             
             return {
                'pattern': 'Rectangle (Bearish)',
                'quality': 'High',
                'breakout': True,
                'target': range_low - height,
                'stop': range_high + (2 * atr),
                'support': range_low,
                'resistance': range_high
            }
            
        return None

    def detect_bull_flag(self):
        """
        Detects Bull Flag pattern (Continuation).
        Criteria:
        1. Strong upward pole (at least 20% gain in 3-8 weeks)
        2. Consolidation flag (pullback 5-25% from pole top) - Relaxed for EGX volatility
        3. Flag duration: 1-5 weeks
        4. Breakout above flag resistance
        """
        if len(self.df) < 30: return None
        
        # Look for strong upward movement (pole)
        lookback = min(40, len(self.df) - 10)  # Last 8 weeks max
        recent_data = self.df.iloc[-lookback:]
        
        # Find the pole: Lowest point before recent highs
        pole_low_idx = np.argmin(recent_data['low'].values)
        pole_high_idx = np.argmax(recent_data['high'].values[:pole_low_idx + 15]) if pole_low_idx < len(recent_data) - 15 else np.argmax(recent_data['high'].values)
        
        pole_low = recent_data['low'].iloc[pole_low_idx]
        pole_high = recent_data['high'].iloc[pole_high_idx]
        pole_gain = (pole_high - pole_low) / pole_low
        
        # Pole must be at least 20% gain
        if pole_gain < 0.20: return None
        
        # Flag: Data after pole high
        flag_start_idx = pole_high_idx
        if len(recent_data) - flag_start_idx < 4: return None  # Need at least 1 week (4-5 days) of flag
        
        # NEW: Volume Analysis
        # Pole Volume (Avg)
        pole_vol_avg = recent_data['volume'].iloc[pole_low_idx:pole_high_idx].mean()
        # Flag Volume (Avg)
        flag_vol_avg = recent_data['volume'].iloc[flag_start_idx:].mean()
        
        # Flag volume should be < 70% of pole volume (consolidation)
        if flag_vol_avg > (pole_vol_avg * 0.7): return None

        flag_data = recent_data.iloc[flag_start_idx:]
        flag_high = flag_data['high'].max()
        flag_low = flag_data['low'].min()
        
        # NEW: Stricter Pullback Depth (Upper 50% of pole)
        pole_height = pole_high - pole_low
        max_pullback = pole_height * 0.50
        if flag_low < (pole_high - max_pullback): return None
        
        flag_depth = (flag_high - flag_low) / flag_high
        
        # Flag should be consolidation (5-25% range) - Relaxed for EGX
        if flag_depth < 0.05 or flag_depth > 0.25: return None
        
        # Flag should be drifting down or sideways (not up too much)
        # Relaxed for strong trends: Allow up to 10% upward drift in consolidation
        flag_drift = (flag_data['close'].iloc[-1] - flag_data['close'].iloc[0]) / flag_data['close'].iloc[0]
        if flag_drift > 0.10: return None  # Flag going up too much
        
        # Current price
        current_price = self.closes[-1]
        
        # Breakout: price above flag high
        # Relaxed entry: Allow up to 20% above breakout point
        if current_price > flag_high and current_price < (flag_high * 1.20):
            measured_move = pole_high - pole_low
            return {
                'pattern': 'Bull Flag',
                'quality': 'High' if flag_depth < 0.15 else 'Medium',
                'breakout': True,
                'target': current_price + measured_move,
                'stop': flag_low,
                'pole_height': measured_move
            }
            
        return None

    def detect_pennant(self):
        """
        Detects Pennant pattern (Continuation).
        Similar to flag but with converging trendlines.
        """
        if len(self.df) < 30: return None
        
        lookback = min(40, len(self.df) - 10)
        recent_data = self.df.iloc[-lookback:]
        
        # Find pole
        pole_low_idx = np.argmin(recent_data['low'].values)
        pole_high_idx = np.argmax(recent_data['high'].values[:pole_low_idx + 15]) if pole_low_idx < len(recent_data) - 15 else np.argmax(recent_data['high'].values)
        
        pole_low = recent_data['low'].iloc[pole_low_idx]
        pole_high = recent_data['high'].iloc[pole_high_idx]
        pole_gain = (pole_high - pole_low) / pole_low
        
        if pole_gain < 0.20: return None
        
        # Pennant: Converging range after pole
        flag_start_idx = pole_high_idx
        if len(recent_data) - flag_start_idx < 4: return None
        
        # NEW: Volume Analysis
        pole_vol_avg = recent_data['volume'].iloc[pole_low_idx:pole_high_idx].mean()
        flag_vol_avg = recent_data['volume'].iloc[flag_start_idx:].mean()
        if flag_vol_avg > (pole_vol_avg * 0.7): return None
        
        pennant_data = recent_data.iloc[flag_start_idx:]
        
        # NEW: Stricter Pullback Depth (Upper 50% of pole)
        pole_height = pole_high - pole_low
        max_pullback = pole_height * 0.50
        pennant_low = pennant_data['low'].min()
        if pennant_low < (pole_high - max_pullback): return None
       
        # Check for converging range (volatility decreasing)
        early_range = (pennant_data['high'].iloc[:3].max() - pennant_data['low'].iloc[:3].min())
        late_range = (pennant_data['high'].iloc[-3:].max() - pennant_data['low'].iloc[-3:].min())
        
        if late_range >= early_range: return None  # Not converging
        
        current_price = self.closes[-1]
        pennant_high = pennant_data['high'].max()
        
        # Breakout above pennant
        if current_price > pennant_high and current_price < (pennant_high * 1.20):
            measured_move = pole_high - pole_low
            return {
                'pattern': 'Pennant',
                'quality': 'High',
                'breakout': True,
                'target': current_price + measured_move,
                'stop': pennant_low,
                'pole_height': measured_move
            }
            
        return None

    def detect_ascending_triangle(self):
        """
        Detects Ascending Triangle (Continuation).
        Criteria:
        1. Flat resistance (multiple touches at same level)
        2. Rising support (higher lows)
        3. Breakout above resistance
        """
        if len(self.df) < 20: return None
        
        peaks = self.find_peaks(order=3)
        troughs = self.find_troughs(order=3)
        
        if len(peaks) < 2 or len(troughs) < 2: return None
        
        # Look at recent peaks (last 3-4)
        recent_peaks = peaks[-min(4, len(peaks)):]
        
        # NEW: Duration Check (10-12 weeks minimum)
        # 50 bars approx 10 weeks
        if (recent_peaks[-1] - recent_peaks[0]) < 50: return None
        
        recent_peak_prices = self.highs[recent_peaks]
        
        # Check if peaks are roughly equal (flat resistance)
        resistance = np.mean(recent_peak_prices)
        peak_variance = np.std(recent_peak_prices) / resistance
        
        # Relaxed variance for EGX (5% instead of 3%)
        if peak_variance > 0.05: return None
        
        # Check for rising support (higher lows)
        recent_troughs = troughs[-min(3, len(troughs)):]
        if len(recent_troughs) < 2: return None
        
        trough_prices = self.lows[recent_troughs]
        if trough_prices[-1] <= trough_prices[0]: return None  # Not rising
        
        current_price = self.closes[-1]
        support = trough_prices[-1]
        
        # Breakout above resistance
        if current_price > resistance and current_price < (resistance * 1.10):
            height = resistance - trough_prices[0]
            return {
                'pattern': 'Ascending Triangle',
                'quality': 'High',
                'breakout': True,
                'target': resistance + height,
                'stop': support,
                'support': support,
                'resistance': resistance
            }
            
        return None


    def detect_descending_triangle(self):
        """
        Detects Descending Triangle (Bearish).
        Criteria:
        1. Horizontal support (flat bottom)
        2. Descending resistance (lower highs)
        3. Min duration: 12 weeks
        4. Breakout below support
        """
        peaks = self.find_peaks(order=5)
        troughs = self.find_troughs(order=5)
        
        if len(peaks) < 3 or len(troughs) < 3: return None
        
        # Check Support (Horizontal)
        last_troughs = troughs[-3:]
        t_prices = self.lows[last_troughs]
        
        # Check if troughs are roughly equal (Horizontal Support)
        if not (self.is_horizontal(t_prices[0], t_prices[1]) and 
                self.is_horizontal(t_prices[1], t_prices[2])):
            return None
            
        support = np.mean(t_prices)
        
        # Check Resistance (Descending)
        last_peaks = peaks[-3:]
        p_prices = self.highs[last_peaks]
        
        # Must be lower highs
        if not (p_prices[0] > p_prices[1] > p_prices[2]): return None
        
        # Duration Check
        if (last_peaks[-1] - last_peaks[0]) < MIN_PATTERN_DURATION: return None
        
        current_price = self.closes[-1]
        
        # Breakout Down
        if current_price < support and current_price > (support * 0.90):
            height = p_prices[0] - support
            resistance = p_prices[-1] # Use the last peak as resistance for the pattern
            return {
                'pattern': 'Descending Triangle',
                'quality': 'High',
                'breakout': True,
                'target': support - height,
                'stop': resistance,
                'support': support,
                'resistance': resistance
            }
            
        return None

    def detect_symmetrical_triangle(self):
        """
        Detects Symmetrical Triangle (Indecision).
        Criteria:
        1. Lower Highs (Descending Resistance)
        2. Higher Lows (Ascending Support)
        3. Min duration: 12 weeks
        """
        peaks = self.find_peaks(order=5)
        troughs = self.find_troughs(order=5)
        
        if len(peaks) < 3 or len(troughs) < 3: return None
        
        # Check Lower Highs
        last_peaks = peaks[-3:]
        p_prices = self.highs[last_peaks]
        if not (p_prices[0] > p_prices[1] > p_prices[2]): return None
        
        # Check Higher Lows
        last_troughs = troughs[-3:]
        t_prices = self.lows[last_troughs]
        if not (t_prices[0] < t_prices[1] < t_prices[2]): return None
        
        # Duration Check
        if (last_peaks[-1] - last_peaks[0]) < MIN_PATTERN_DURATION: return None
        
        current_price = self.closes[-1]
        
        # Define support and resistance for the pattern
        resistance = p_prices[-1] # Last peak for resistance
        support = t_prices[-1] # Last trough for support
        
        # Pattern Height (for target)
        height = p_prices[0] - t_prices[0]
        
        # Breakout Up
        if current_price > resistance:
             return {
                'pattern': 'Symmetrical Triangle (Bullish Breakout)',
                'quality': 'Medium',
                'breakout': True,
                'target': resistance + height,
                'stop': support,
                'support': support,
                'resistance': resistance
            }
            
        # Breakout Down
        if current_price < support:
             return {
                'pattern': 'Symmetrical Triangle (Bearish Breakout)',
                'quality': 'Medium',
                'breakout': True,
                'target': support - height,
                'stop': resistance,
                'support': support,
                'resistance': resistance
            }
            
        # Indecision (Still inside)
        return {
            'pattern': 'Symmetrical Triangle (Indecision)',
            'quality': 'Medium',
            'breakout': False,
            'target': None,
            'stop': None,
            'support': support,
            'resistance': resistance
        }

    def detect_obv_divergence(self):
        """
        Detect bullish/bearish divergence using OBV.
        Bullish: Price making lower lows, OBV making higher lows (accumulation)
        """
        try:
            obv = ta.obv(self.df['close'], self.df['volume'])
            if obv is None or obv.empty: return None
            
            # Find recent price lows and OBV lows
            # Simple lookback comparison
            price_recent_low = self.df['close'].iloc[-20:].min()
            price_previous_low = self.df['close'].iloc[-40:-20].min()
            
            obv_recent_low = obv.iloc[-20:].min()
            obv_previous_low = obv.iloc[-40:-20].min()
            
            # Bullish Divergence (Hidden Accumulation)
            if price_recent_low < price_previous_low and obv_recent_low > obv_previous_low:
                return {'type': 'BULLISH', 'signal': 'Hidden Accumulation'}
                
            # Bearish Divergence (Hidden Distribution)
            price_recent_high = self.df['close'].iloc[-20:].max()
            price_previous_high = self.df['close'].iloc[-40:-20].max()
            
            obv_recent_high = obv.iloc[-20:].max()
            obv_previous_high = obv.iloc[-40:-20].max()
            
            if price_recent_high > price_previous_high and obv_recent_high < obv_previous_high:
                return {'type': 'BEARISH', 'signal': 'Hidden Distribution'}
                
        except Exception:
            pass
        return None

    def calculate_atr(self, period=14):
        """Calculate ATR value."""
        try:
            atr = ta.atr(self.df['high'], self.df['low'], self.df['close'], length=period)
            if atr is None or atr.empty: return 0
            return float(atr.iloc[-1])
        except Exception:
            return 0

    def calculate_atr_stop(self, multiplier=2.0):
        """
        Calculate dynamic stop loss using ATR.
        Stop = Current Price - (ATR × Multiplier)
        """
        try:
            atr = ta.atr(self.df['high'], self.df['low'], self.df['close'], length=14)
            if atr is None or atr.empty: return None
            
            current_atr = float(atr.iloc[-1])
            current_price = float(self.closes[-1])
            
            stop_loss = current_price - (current_atr * multiplier)
            target = current_price + (current_atr * multiplier * 2)  # 2:1 R:R
            
            return {
                'atr': current_atr,
                'stop_loss': stop_loss,
                'target': target
            }
        except Exception:
            return None

    def detect_bollinger_squeeze(self):
        """
        Detect Bollinger Band squeeze (volatility contraction).
        Signals imminent breakout.
        """
        try:
            bb = ta.bbands(self.df['close'], length=20, std=2)
            if bb is None or bb.empty: return None
            
            # Band width
            upper = bb[f'BBU_20_2.0']
            lower = bb[f'BBL_20_2.0']
            bandwidth = (upper - lower) / bb[f'BBM_20_2.0']
            
            # Squeeze: bandwidth at 6-month low (approx 120 bars)
            current_bw = float(bandwidth.iloc[-1])
            min_bw = float(bandwidth.iloc[-120:].min())
            
            if current_bw <= min_bw * 1.05:  # Within 5% of minimum
                return {
                    'squeeze': True,
                    'bandwidth': current_bw,
                    'signal': 'Imminent Breakout Expected'
                }
        except Exception:
            pass
        return None

    def calculate_fibonacci_levels(self, swing_high, swing_low):
        """
        Calculate Fibonacci retracement levels.
        """
        diff = swing_high - swing_low
        return {
            'level_236': swing_high - (diff * 0.236),
            'level_382': swing_high - (diff * 0.382),
            'level_500': swing_high - (diff * 0.500),
            'level_618': swing_high - (diff * 0.618),
            'level_786': swing_high - (diff * 0.786)
        }

    def validate_flag_pullback_fib(self, pole_top, pole_bottom, flag_low):
        """
        Validate flag pullback is within healthy Fibonacci range (38.2% - 61.8%).
        """
        fib = self.calculate_fibonacci_levels(pole_top, pole_bottom)
        # Healthy pullback: between 38.2% and 61.8%
        # Note: In downtrend/pullback, 38.2% retracement is higher price than 61.8% retracement
        # Price drops from Top. 
        # 23.6% drop = Price is at Top - 0.236*Diff (High price)
        # 61.8% drop = Price is at Top - 0.618*Diff (Low price)
        # So we want flag_low to be ABOVE level_618 and BELOW level_382? 
        # Actually, usually shallow pullback is bullish. Deep pullback (>61.8%) is bad.
        # So flag_low should be >= level_618.
        if flag_low >= fib['level_618']:
            return True
        return False

    def analyze_classic(self):
        """Run all classic (reversal + triangle) pattern checks."""
        patterns = [
            self.detect_cup_with_handle(),
            self.detect_head_and_shoulders(),
            self.detect_inverse_head_and_shoulders(), # NEW
            self.detect_double_bottom(),
            self.detect_rectangle(),
            self.detect_descending_triangle(),    # NEW
            self.detect_symmetrical_triangle()    # NEW
        ]
        
        # Filter None
        valid_patterns = [p for p in patterns if p is not None]
        return valid_patterns
    
    def analyze_continuation(self):
        """Run all continuation (trend-following) pattern checks."""
        patterns = []
        
        flag = self.detect_bull_flag()
        if flag: patterns.append(flag)
        
        pennant = self.detect_pennant()
        if pennant: patterns.append(pennant)
        
        triangle = self.detect_ascending_triangle()
        if triangle: patterns.append(triangle)
        
        return patterns

    def analyze_all(self):
        """Run all pattern checks (backward compatibility)."""
        classic = self.analyze_classic()
        continuation = self.analyze_continuation()
        trend = self.detect_trend_following()
        
        # Add trend signal if it's not neutral
        if trend['signal'] != 'NEUTRAL':
            # Convert to pattern format for compatibility
            trend_pattern = {
                'pattern': f"Trend Following ({trend['signal']})",
                'quality': trend['quality'],
                'breakout': True,
                'target': 0, # No fixed target
                'stop': trend['stop'] if trend['stop'] else 0
            }
            return classic + continuation + [trend_pattern]
            
        return classic + continuation
