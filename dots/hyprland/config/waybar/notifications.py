#!/usr/bin/env python3
"""Waybar status/toggle for Mako's Do Not Disturb mode."""
import json
import os
import subprocess
import sys

MODE = "do-not-disturb"


def mako(*args):
    return subprocess.run(["makoctl", *args], check=True, capture_output=True,
                          text=True, timeout=3).stdout


def refresh_bars():
    # Refresh every bar owned by this user after the toggle has completed.
    try:
        subprocess.run(["pkill", "-RTMIN+7", "-u", str(os.getuid()), "-x", "waybar"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=2)
    except (OSError, subprocess.SubprocessError):
        pass  # The periodic status update is also available.


def main():
    if sys.argv[1:] not in ([], ["toggle"]):
        print("Usage: notifications.py [toggle]", file=sys.stderr)
        return 2
    toggle = bool(sys.argv[1:])
    failed = False
    try:
        if toggle:
            # Atomic toggle preserves any other active Mako modes.
            mako("mode", "-t", MODE)
        paused = MODE in {line.strip() for line in mako("mode").splitlines()}
        status = {
            "text": "\uf1f6" if paused else "\uf0f3",
            "class": "dnd" if paused else "enabled",
            "tooltip": ("Notifications paused · Do Not Disturb\nClick to enable notifications"
                        if paused else "Notifications enabled\nClick to pause notifications"),
        }
    except (OSError, subprocess.SubprocessError):
        failed = True
        status = {"text": "\uf0f3 ?", "class": "unavailable",
                  "tooltip": "Mako unavailable — check that the notification service is running"}
        if toggle:
            print("Could not toggle notifications: Mako is unavailable.", file=sys.stderr)
    if toggle:
        refresh_bars()
    print(json.dumps(status, ensure_ascii=False))
    # Status queries always return JSON, even when the session bus is unavailable.
    return 1 if toggle and failed else 0


if __name__ == "__main__":
    sys.exit(main())
