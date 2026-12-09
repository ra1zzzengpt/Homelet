#!/usr/bin/env python3
"""Install or update only Let desktop dotfiles."""
from let.app import main

if __name__ == '__main__':
    main(dots_only=True)
