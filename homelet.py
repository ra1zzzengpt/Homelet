#!/usr/bin/env python3
"""Homelet — personal setup wizard for the themes and dotfiles in this repository."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "installers"))
from homelet.app import main

if __name__ == '__main__':
    main()
