#!/usr/bin/env python3
"""Publish workspace state to Waybar on Hyprland socket events."""
import fcntl
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import threading
import time

# Waybar keeps the pill state in each module. Events push updates immediately,
# but a missed realtime signal or a Waybar restart would leave a pill stale
# until the next workspace change, so re-send every module periodically.
RESYNC_SECONDS = 3

runtime = Path(os.environ['XDG_RUNTIME_DIR'])
directory = runtime / 'minimal-hyprland'
directory.mkdir(mode=0o700, exist_ok=True)
lock = (directory / 'workspaces.lock').open('w')
try:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
except BlockingIOError:
    raise SystemExit(0)


def query(name):
    return json.loads(subprocess.check_output(['hyprctl', '-j', name], timeout=3))


def notify(number):
    subprocess.run(['pkill', '-u', str(os.getuid()), f'-RTMIN+{number + 10}', '-x', 'waybar'],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)


def refresh():
    active = query('activeworkspace').get('id')
    occupied = {w['id'] for w in query('workspaces') if w.get('windows', 0) > 0}
    for number in range(1, 10):
        state = 'active' if number == active else 'occupied' if number in occupied else 'empty'
        path = directory / f'workspace-{number}.json'
        content = json.dumps({'text': str(number), 'class': state}) + '\n'
        if path.exists() and path.read_text() == content:
            continue
        temp = path.with_suffix('.tmp')
        temp.write_text(content)
        temp.replace(path)
        notify(number)


def resync():
    while True:
        time.sleep(RESYNC_SECONDS)
        for number in range(1, 10):
            notify(number)


threading.Thread(target=resync, daemon=True).start()


instance = os.environ['HYPRLAND_INSTANCE_SIGNATURE']
socket_path = runtime / 'hypr' / instance / '.socket2.sock'
while True:
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
            sock.connect(str(socket_path))
            refresh()
            with sock.makefile() as events:
                for line in events:
                    name = line.partition('>>')[0]
                    if name in {'workspace', 'workspacev2', 'focusedmon', 'focusedmonv2',
                                'openwindow', 'closewindow', 'movewindow', 'movewindowv2',
                                'createworkspace', 'destroyworkspace'}:
                        try:
                            refresh()
                        except (OSError, ValueError, subprocess.SubprocessError):
                            pass
    except (OSError, ValueError, subprocess.SubprocessError):
        time.sleep(2)
