#!/usr/bin/env python
"""Launcher script for market_analyzer"""
import sys
import os

# Add src to path
sys.path.insert(0, os.path.dirname(__file__))

from src.main.market_analyzer import main

if __name__ == "__main__":
    main()
