"""
Output Formatter Module
Converts analysis results to JSON format with detailed explanations.
"""

import json
from datetime import datetime
from typing import List, Dict, Any, Optional

class OutputFormatter:
    """Formats analysis results into structured JSON with explanations."""
    
    @staticmethod
    def format_single_stock_analysis(symbol: str, price: float, patterns: List[Dict], 
                                     trend_breakout: Optional[Dict], 
                                     volume_spike: bool) -> Dict[str, Any]:
        """Format single stock analysis to JSON."""
        
        result = {
            "metadata": {
                "analysis_date": datetime.now().strftime("%Y-%m-%d"),
                "analysis_time": datetime.now().strftime("%H:%M:%S"),
                "timeframe": "Weekly",
                "methodology": "Peter Brandt Classical Analysis"
            },
            "stock": {
                "symbol": symbol,
                "current_price": round(price, 2),
                "currency": "EGP" if symbol.startswith("EGX") else "USD"
            },
            "patterns_detected": [],
            "trendline_analysis": {},
            "volume_analysis": {
                "volume_spike": bool(volume_spike),
                "explanation": "Strong volume confirmation (1.5x+ above average)" if volume_spike else "Normal volume"
            },
            "risk_management": {},
            "recommendation": {}
        }
        
        # Format patterns
        if patterns:
            for p in patterns:
                pattern_obj = {
                    "pattern_name": p['pattern'],
                    "pattern_type": "Bearish" if "Bearish" in p['pattern'] else "Bullish",
                    "quality_score": p['quality'],
                    "quality_explanation": f"{p['quality']} quality formation - meets classical pattern criteria",
                    "breakout_confirmed": bool(p['breakout']),
                    "breakout_explanation": "Price closed above resistance with volume confirmation" if p['breakout'] else "Pattern forming, waiting for breakout",
                    "target_price": round(p['target'], 2),
                    "target_explanation": f"Measured move based on pattern height",
                    "stop_loss": round(p['stop'], 2),
                    "stop_explanation": "Pattern invalidation point - exit if weekly close below this level",
                    "risk_reward_ratio": round((p['target'] - price) / (price - p['stop']), 2) if (price - p['stop']) != 0 else 0,
                    "confidence": p['quality']
                }
                result["patterns_detected"].append(pattern_obj)
                
            # Risk Management
            best_pattern = patterns[0]
            entry = round(price, 2)
            target = round(best_pattern['target'], 2)
            stop = round(best_pattern['stop'], 2)
            
            result["risk_management"] = {
                "entry_price": entry,
                "target_price": target,
                "target_gain_pct": round(((target - entry) / entry) * 100, 1),
                "stop_loss": stop,
                "max_loss_pct": round(((stop - entry) / entry) * 100, 1),
                "risk_reward_ratio": round((target - entry) / (entry - stop), 2) if (entry - stop) != 0 else 0,
                "position_sizing_guide": "Risk 1-2% of portfolio capital on this trade",
                "exit_strategy": [
                    f"Sell 50% at {round((entry + target) / 2, 2)} (+{round((((entry + target) / 2 - entry) / entry) * 100, 1)}%)",
                    f"Sell remaining 50% at {target} (+{round(((target - entry) / entry) * 100, 1)}%)",
                    f"Exit all if weekly close below {stop}"
                ]
            }
            
            # Recommendation
            if any(p['breakout'] for p in patterns):
                signal = "STRONG BUY" if volume_spike else "BUY"
                reasoning = f"Confirmed {best_pattern['pattern']} breakout"
                if volume_spike:
                    reasoning += " with high volume confirmation"
            else:
                signal = "NEUTRAL"
                reasoning = "Pattern forming but breakout not yet confirmed"
                
            result["recommendation"] = {
                "signal": signal,
                "reasoning": reasoning,
                "confidence": best_pattern['quality'],
                "time_horizon": "3-6 months (weekly timeframe)"
            }
        else:
            result["patterns_detected"] = []
            result["recommendation"] = {
                "signal": "NEUTRAL",
                "reasoning": "No clear classical patterns detected at this time",
                "confidence": "N/A",
                "time_horizon": "Wait for pattern formation"
            }
        
        # Trendline Analysis
        if trend_breakout:
            result["trendline_analysis"] = {
                "breakout_type": trend_breakout['type'],
                "trendline_touches": trend_breakout['touches'],
                "rule_of_4_satisfied": trend_breakout['touches'] >= 3,
                "breakout_price": round(trend_breakout['breakout_price'], 2),
                "explanation": f"Trendline with {trend_breakout['touches']} touches broken - significant event"
            }
        else:
            result["trendline_analysis"] = {
                "status": "No major trendline breakouts detected",
                "explanation": "Price respecting current trendlines"
            }
        
        return result

    @staticmethod
    def format_dual_strategy_analysis(symbol: str, price: float, 
                                     classic_patterns: List[Dict],
                                     continuation_patterns: List[Dict],
                                     volume_spike: bool) -> Dict[str, Any]:
        """Format dual-strategy analysis (Classic + Continuation) to JSON."""
        
        result = {
            "metadata": {
                "analysis_date": datetime.now().strftime("%Y-%m-%d"),
                "analysis_time": datetime.now().strftime("%H:%M:%S"),
                "timeframe": "Weekly",
                "methodology": "Dual Strategy Analysis (Reversal + Continuation)"
            },
            "stock": {
                "symbol": symbol,
                "current_price": round(price, 2),
                "currency": "EGP" if symbol.startswith("EGX") else "USD"
            },
            "classic_patterns": {
                "description": "Peter Brandt Classical Patterns (Reversal Focus)",
                "patterns_detected": [],
                "recommendation": {}
            },
            "continuation_patterns": {
                "description": "Continuation Patterns (Trend Following)",
                "patterns_detected": [],
                "recommendation": {}
            },
            "volume_analysis": {
                "volume_spike": bool(volume_spike),
                "explanation": "Strong volume confirmation (1.5x+ above average)" if volume_spike else "Normal volume"
            },
            "final_recommendation": {}
        }
        
        # Format Classic Patterns
        if classic_patterns:
            for p in classic_patterns:
                pattern_obj = {
                    "pattern": p['pattern'],
                    "quality": p['quality'],
                    "breakout": bool(p['breakout']),
                    "target": round(p['target'], 2),
                    "stop_loss": round(p['stop'], 2)
                }
                result["classic_patterns"]["patterns_detected"].append(pattern_obj)
            
            best_classic = classic_patterns[0]
            if any(p['breakout'] for p in classic_patterns):
                result["classic_patterns"]["recommendation"] = {
                    "signal": "BUY",
                    "reasoning": f"Confirmed {best_classic['pattern']} breakout",
                    "target": round(best_classic['target'], 2),
                    "stop_loss": round(best_classic['stop'], 2),
                    "exit_strategy": "Exit on weekly close below stop loss OR target reached"
                }
            else:
                result["classic_patterns"]["recommendation"] = {
                    "signal": "NEUTRAL",
                    "reasoning": "Pattern forming but not confirmed",
                    "target": None,
                    "stop_loss": None,
                    "exit_strategy": "Wait for breakout"
                }
        else:
            result["classic_patterns"]["recommendation"] = {
                "signal": "NEUTRAL",
                "reasoning": "No classic reversal patterns detected",
                "target": None,
                "stop_loss": None,
                "exit_strategy": "N/A"
            }
        
        # Format Continuation Patterns
        if continuation_patterns:
            for p in continuation_patterns:
                pattern_obj = {
                    "pattern": p['pattern'],
                    "quality": p['quality'],
                    "breakout": bool(p['breakout']),
                    "target": round(p['target'], 2),
                    "stop_loss": round(p.get('stop', 0), 2),
                    "pole_height": round(p.get('pole_height', 0), 2) if 'pole_height' in p else None
                }
                result["continuation_patterns"]["patterns_detected"].append(pattern_obj)
            
            best_cont = continuation_patterns[0]
            if any(p['breakout'] for p in continuation_patterns):
                result["continuation_patterns"]["recommendation"] = {
                    "signal": "BUY",
                    "reasoning": f"{best_cont['pattern']} breakout confirmed with volume" if volume_spike else f"{best_cont['pattern']} breakout confirmed",
                    "target": round(best_cont['target'], 2),
                    "stop_loss": round(best_cont.get('stop', 0), 2),
                    "exit_strategy": "Exit on weekly close below support OR target reached",
                    "time_horizon": "2-8 weeks for target"
                }
            else:
                result["continuation_patterns"]["recommendation"] = {
                    "signal": "NEUTRAL",
                    "reasoning": "Pattern forming but breakout not confirmed",
                    "target": None,
                    "stop_loss": None,
                    "exit_strategy": "Wait for breakout"
                }
        else:
            result["continuation_patterns"]["recommendation"] = {
                "signal": "NEUTRAL",
                "reasoning": "No continuation patterns detected",
                "target": None,
                "stop_loss": None,
                "exit_strategy": "N/A"
            }
        
        # Final Recommendation (Pick strongest signal)
        classic_signal = result["classic_patterns"]["recommendation"]["signal"]
        cont_signal = result["continuation_patterns"]["recommendation"]["signal"]
        
        if cont_signal == "BUY":
            result["final_recommendation"] = {
                "primary_signal": "BUY",
                "source": "Continuation Patterns",
                "confidence": "High" if volume_spike else "Medium",
                "notes": "Strong continuation pattern detected. Ideal for trending markets."
            }
        elif classic_signal == "BUY":
            result["final_recommendation"] = {
                "primary_signal": "BUY",
                "source": "Classic Patterns",
                "confidence": "High" if volume_spike else "Medium",
                "notes": "Reversal pattern confirmed. Potential trend change."
            }
        else:
            result["final_recommendation"] = {
                "primary_signal": "NEUTRAL",
                "source": "Both Strategies",
                "confidence": "N/A",
                "notes": "No clear signals from either strategy at this time."
            }
        
        return result

    @staticmethod
    def format_tri_strategy_analysis(symbol: str, price: float, 
                                     strategies: Dict[str, Any],
                                     volume_spike: bool,
                                     advanced_indicators: Dict[str, Any] = None) -> Dict[str, Any]:
        """Format Tri-Strategy analysis (Classic + Continuation + Trend) to JSON."""
        
        result = {
            "metadata": {
                "analysis_date": datetime.now().strftime("%Y-%m-%d"),
                "analysis_time": datetime.now().strftime("%H:%M:%S"),
                "timeframe": "Weekly",
                "methodology": "Tri-Strategy Analysis (Reversal + Continuation + Trend)"
            },
            "stock": {
                "symbol": symbol,
                "current_price": round(price, 2),
                "currency": "EGP" if symbol.startswith("EGX") else "USD"
            },
            "strategies": {
                "classic_patterns": {
                    "description": "Reversal Patterns (Peter Brandt)",
                    "signal": strategies['classical']['signal'],
                    "patterns_detected": [],
                    "recommendation": {}
                },
                "continuation_patterns": {
                    "description": "Momentum Patterns (Flags/Triangles)",
                    "signal": strategies['continuation']['signal'],
                    "patterns_detected": [],
                    "recommendation": {}
                },
                "trend_following": {
                    "description": "Trend Following (MA Crossover)",
                    "signal": strategies['trend']['signal'],
                    "indicators": strategies['trend'].get('details', {}),
                    "recommendation": {
                        "action": strategies['trend']['signal'],
                        "target": strategies['trend']['details'].get('target') if strategies['trend'].get('details') else None,
                        "stop_loss": round(strategies['trend']['details']['stop'], 2) if strategies['trend'].get('details') and strategies['trend']['details'].get('stop') else None,
                        "reasoning": "Price > 10MA > 20MA > 50MA with strong ADX" if strategies['trend']['signal'] == 'BUY' else "Trend breakdown" if strategies['trend']['signal'] == 'SELL' else "No clear trend signal"
                    }
                }
            },
            "advanced_indicators": advanced_indicators or {},
            "volume_analysis": {
                "volume_spike": bool(volume_spike),
                "explanation": "Strong volume confirmation (1.5x+ above average)" if volume_spike else "Normal volume"
            },
            "final_consensus": {}
        }
        
        # 1. Classic Patterns Logic
        classic_patterns = strategies['classical']['patterns']
        if classic_patterns:
            best_classic = classic_patterns[0]
            for p in classic_patterns:
                result["strategies"]["classic_patterns"]["patterns_detected"].append({
                    "pattern": p['pattern'],
                    "quality": p['quality'],
                    "breakout": bool(p['breakout']),
                    "target": round(p['target'], 2),
                    "stop_loss": round(p['stop'], 2)
                })
            
            if strategies['classical']['signal'] == "BUY":
                result["strategies"]["classic_patterns"]["recommendation"] = {
                    "action": "BUY",
                    "reasoning": f"Confirmed {best_classic['pattern']} breakout",
                    "target": round(best_classic['target'], 2),
                    "stop_loss": round(best_classic['stop'], 2)
                }
            elif strategies['classical']['signal'] == "SELL":
                result["strategies"]["classic_patterns"]["recommendation"] = {
                    "action": "SELL",
                    "reasoning": f"Confirmed {best_classic['pattern']} breakdown",
                    "target": round(best_classic['target'], 2),
                    "stop_loss": round(best_classic['stop'], 2)
                }
            else:
                result["strategies"]["classic_patterns"]["recommendation"] = {
                    "action": "WAIT",
                    "reasoning": "Pattern forming but not confirmed"
                }
        else:
             result["strategies"]["classic_patterns"]["recommendation"] = {
                "action": "WAIT",
                "reasoning": "No reversal patterns found"
            }

        # 2. Continuation Patterns Logic
        continuation_patterns = strategies['continuation']['patterns']
        if continuation_patterns:
            best_cont = continuation_patterns[0]
            for p in continuation_patterns:
                result["strategies"]["continuation_patterns"]["patterns_detected"].append({
                    "pattern": p['pattern'],
                    "quality": p['quality'],
                    "breakout": bool(p['breakout']),
                    "target": round(p['target'], 2),
                    "stop_loss": round(p.get('stop', 0), 2)
                })
            
            if strategies['continuation']['signal'] == "BUY":
                result["strategies"]["continuation_patterns"]["recommendation"] = {
                    "action": "BUY",
                    "reasoning": f"Confirmed {best_cont['pattern']} breakout",
                    "target": round(best_cont['target'], 2),
                    "stop_loss": round(best_cont.get('stop', 0), 2)
                }
            else:
                result["strategies"]["continuation_patterns"]["recommendation"] = {
                    "action": "WAIT",
                    "reasoning": "Pattern forming but not confirmed"
                }
        else:
            result["strategies"]["continuation_patterns"]["recommendation"] = {
                "action": "WAIT",
                "reasoning": "No continuation patterns found"
            }

        # 3. Final Consensus Logic
        signals = [
            strategies['classical']['signal'],
            strategies['continuation']['signal'],
            strategies['trend']['signal']
        ]
        
        buy_count = signals.count("BUY")
        sell_count = signals.count("SELL")
        
        if buy_count >= 2:
            consensus = "STRONG BUY"
            reason = "Confluence of multiple strategies"
        elif buy_count == 1:
            consensus = "BUY"
            # Identify which one
            if signals[0] == "BUY": reason = "Classic Reversal Pattern"
            elif signals[1] == "BUY": reason = "Continuation Pattern"
            else: reason = "Trend Following Signal"
        elif sell_count >= 1:
            consensus = "SELL"
            reason = "Bearish signal detected"
        else:
            consensus = "NEUTRAL"
            reason = "No clear actionable signals"
            
        result["final_consensus"] = {
            "signal": consensus,
            "confidence": "High" if buy_count >= 2 else "Medium",
            "reasoning": reason
        }
        
        return result

    @staticmethod
    def format_market_scan(results: List[Dict]) -> Dict[str, Any]:
        """Format market scan results to JSON (Tri-Strategy)."""
        
        # Calculate summary
        strong_buy = []
        buy = []
        
        for r in results:
            # Determine signal strength
            signals = []
            strat = r.get('strategies', {})
            
            if strat.get('classical', {}).get('signal') == 'BUY':
                signals.append('BUY')
            if strat.get('continuation', {}).get('signal') == 'BUY':
                signals.append('BUY')
            if strat.get('trend', {}).get('signal') == 'BUY':
                signals.append('BUY')
                
            if len(signals) >= 2:
                strong_buy.append(r)
            elif len(signals) == 1:
                buy.append(r)
        
        output = {
            "metadata": {
                "scan_date": datetime.now().strftime("%Y-%m-%d"),
                "scan_time": datetime.now().strftime("%H:%M:%S"),
                "timeframe": "Weekly",
                "total_stocks_scanned": len(results)
            },
            "summary": {
                "strong_buy_signals": len(strong_buy),
                "buy_signals": len(buy),
                "neutral": len(results) - len(strong_buy) - len(buy),
                "total_analyzed": len(results)
            },
            "top_picks": [],
            "detailed_results": []
        }
        
        # Top Picks (Strong Buy)
        for i, r in enumerate(strong_buy[:10], 1):
            # Find best pattern/signal for display
            reason = "Multi-Strategy Confluence"
            target = 0
            stop = 0
            strat = r.get('strategies', {})
            
            if strat.get('classical', {}).get('signal') == 'BUY':
                p = strat['classical']['patterns'][0]
                reason = p['pattern']
                target = p['target']
                stop = p['stop']
            elif strat.get('continuation', {}).get('signal') == 'BUY':
                p = strat['continuation']['patterns'][0]
                reason = p['pattern']
                target = p['target']
                stop = p.get('stop', 0)
            elif strat.get('trend', {}).get('signal') == 'BUY':
                reason = "Trend Following (MA)"
                stop = strat['trend'].get('details', {}).get('stop', 0)
                
            output["top_picks"].append({
                "rank": i,
                "symbol": r.get('symbol', 'N/A'),
                "price": round(r['price'], 2),
                "signal": "STRONG BUY",
                "primary_reason": reason,
                "target": round(target, 2),
                "stop_loss": round(stop, 2)
            })
        
        # Detailed Results
        for r in results:
            # Consensus Signal
            signals = []
            reasons = []
            strat = r.get('strategies', {})
            
            if strat.get('classical', {}).get('signal') == 'BUY':
                signals.append('BUY')
                reasons.append('Classic')
            elif strat.get('classical', {}).get('signal') == 'SELL':
                signals.append('SELL')
                reasons.append('Classic Breakdown')
                
            if strat.get('continuation', {}).get('signal') == 'BUY':
                signals.append('BUY')
                reasons.append('Continuation')
                
            if strat.get('trend', {}).get('signal') == 'BUY':
                signals.append('BUY')
                reasons.append('Trend')
            elif strat.get('trend', {}).get('signal') == 'SELL':
                signals.append('SELL')
                reasons.append('Trend Breakdown')
                
            if signals.count('BUY') >= 2:
                final_sig = "STRONG BUY"
            elif signals.count('BUY') == 1:
                final_sig = "BUY"
            elif 'SELL' in signals:
                final_sig = "SELL"
            else:
                final_sig = "NEUTRAL"
            
            output["detailed_results"].append({
                "symbol": r.get('symbol', 'N/A'),
                "price": round(r['price'], 2),
                "signal": final_sig,
                "strategies_triggered": reasons,
                "volume_spike": bool(r.get('volume_spike', False))
            })
        
        return output
    
    @staticmethod
    def format_shariah_screening(compliant_stocks: List[Dict]) -> Dict[str, Any]:
        """Format Shariah screening results to JSON."""
        
        output = {
            "metadata": {
                "screening_date": datetime.now().strftime("%Y-%m-%d"),
                "methodology": "AAOIFI Standards",
                "criteria": {
                    "max_debt_ratio": 30.0,
                    "prohibited_sectors": ["Finance", "Banking", "Insurance", "Lending"],
                    "debt_calculation": "Total Debt / Market Cap × 100"
                }
            },
            "summary": {
                "total_compliant": len(compliant_stocks)
            },
            "compliant_stocks": []
        }
        
        for stock in compliant_stocks:
            output["compliant_stocks"].append({
                "symbol": stock.symbol,
                "name": stock.name or "N/A",
                "sector": stock.sector or "N/A",
                "debt_ratio": round(stock.debt_ratio, 2) if stock.debt_ratio else None,
                "debt_ratio_explanation": f"Total Debt / Market Cap = {stock.debt_ratio:.2f}%" if stock.debt_ratio else "N/A",
                "market_cap": stock.market_cap,
                "market_cap_formatted": f"{stock.market_cap / 1_000_000:,.1f}M" if stock.market_cap and stock.market_cap < 1_000_000_000 else f"{stock.market_cap / 1_000_000_000:,.2f}B" if stock.market_cap else "N/A",
                "compliant": True,
                "screening_notes": f"Passes all criteria - Debt ratio {stock.debt_ratio:.1f}% < 30%" if stock.debt_ratio else "Passes sector screening"
            })
        
        return output
    
    @staticmethod
    def save_json(data: Dict[str, Any], filepath: str):
        """Save dictionary to JSON file with pretty formatting."""
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
