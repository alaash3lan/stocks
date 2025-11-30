#!/usr/bin/env python
"""Launcher script for test_period"""
import sys
import os

# Add src to path
sys.path.insert(0, os.path.dirname(__file__))

from src.main.test_period import run_period_test
import argparse

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--single', type=str, required=True)
    parser.add_argument('--start-date', type=str, required=True)
    args = parser.parse_args()
    run_period_test(args.single, args.start_date)
