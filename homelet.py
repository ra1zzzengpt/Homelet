#!/usr/bin/env python3
"""Compatibility entry point for the renamed Let installer."""
import runpy
from pathlib import Path

if __name__ == '__main__':
    runpy.run_path(str(Path(__file__).with_name('let.py')), run_name='__main__')
