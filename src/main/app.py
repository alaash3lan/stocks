from flask import Flask, render_template, jsonify, request
import os
import json
import subprocess
from market_analyzer import MarketAnalyzer

app = Flask(__name__)
RESULTS_DIR = os.path.join("results", "latest")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/summary')
def get_summary():
    """Get market summary from latest scan."""
    try:
        with open(os.path.join(RESULTS_DIR, "all_market_analysis.json"), 'r') as f:
            data = json.load(f)
        return jsonify(data)
    except FileNotFoundError:
        return jsonify({"error": "No market scan found. Please run a scan first."}), 404

@app.route('/api/islamic')
def get_islamic():
    """Get Islamic compliant stocks."""
    try:
        with open(os.path.join(RESULTS_DIR, "compliant_stocks.json"), 'r') as f:
            data = json.load(f)
        return jsonify(data)
    except FileNotFoundError:
        return jsonify({"error": "No Islamic list found."}), 404

@app.route('/api/stock/<symbol>')
def get_stock(symbol):
    """Get or run analysis for a single stock."""
    symbol = symbol.upper()
    if ":" not in symbol:
        symbol = f"EGX:{symbol}"
    
    ticker = symbol.split(":")[1]
    json_path = os.path.join(RESULTS_DIR, f"{ticker}_analysis.json")
    
    # If file exists and is recent (today), return it
    # Otherwise, run analysis (this might be slow, but okay for single stock)
    if not os.path.exists(json_path):
        # Run analysis
        try:
            analyzer = MarketAnalyzer()
            analyzer.run_single_stock(ticker)
        except Exception as e:
            return jsonify({"error": str(e)}), 500
            
    if os.path.exists(json_path):
        with open(json_path, 'r') as f:
            data = json.load(f)
        return jsonify(data)
    else:
        return jsonify({"error": "Analysis failed or no data."}), 404

@app.route('/api/run_scan', methods=['POST'])
def run_scan():
    """Trigger a full market scan (Mode 1)."""
    try:
        analyzer = MarketAnalyzer()
        analyzer.run_all_market()
        return jsonify({"status": "success", "message": "Full market scan complete!"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/run_islamic_scan', methods=['POST'])
def run_islamic_scan():
    """Trigger Islamic market scan (Mode 2)."""
    try:
        analyzer = MarketAnalyzer()
        analyzer.run_islamic_analysis()
        return jsonify({"status": "success", "message": "Islamic market scan complete!"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/generate_islamic_list', methods=['POST'])
def generate_islamic_list():
    """Generate Islamic compliant list (Mode 4)."""
    try:
        analyzer = MarketAnalyzer()
        analyzer.run_screen_islamic()
        return jsonify({"status": "success", "message": "Islamic list generated!"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)
