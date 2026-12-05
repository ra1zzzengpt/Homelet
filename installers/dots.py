#!/usr/bin/env python3
"""Install or update only Homelet desktop dotfiles."""
from homelet.app import main

if __name__ == '__main__':
    main(dots_only=True)
