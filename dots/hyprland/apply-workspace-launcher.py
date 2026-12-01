#!/usr/bin/env python3
"""Apply the workspace launcher using the shared panel updater and backups."""
from pathlib import Path
import runpy

if __name__ == '__main__':
    runpy.run_path(str(Path(__file__).resolve().with_name('apply-notification-toggle.py')), run_name='__main__')
