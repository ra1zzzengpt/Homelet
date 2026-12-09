#!/usr/bin/env python3
"""Small CAVA equalizer for the Waybar panel.

Waybar runs this script continuously: each line is one JSON update. CAVA reads
the default output monitor and the script stops it as soon as the bar goes away.
"""
import json
import os
from pathlib import Path
import re
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import time

BARS = 7
GLYPHS = '▁▂▃▄▅▆▇█'
SILENT = GLYPHS[0] * BARS


def source():
    """Use the current default sink; fall back to CAVA's own auto detection."""
    try:
        sink = subprocess.check_output(['pactl', 'get-default-sink'], text=True, timeout=2).strip()
    except (OSError, subprocess.SubprocessError):
        return 'auto'
    return f'{sink}.monitor' if re.fullmatch(r'[A-Za-z0-9_.:-]+', sink) else 'auto'


def config_text(source_name=None):
    source_name = source_name or source()
    return (
        '[general]\n'
        f'framerate = 24\nbars = {BARS}\nsleep_timer = 1\n'
        '[input]\n'
        f'method = pulse\nsource = {source_name}\n'
        '[output]\n'
        'method = raw\nraw_target = /dev/stdout\n'
        'data_format = ascii\nascii_max_range = 100\nchannels = mono\n'
    )


def parse_frame(line):
    try:
        values = [max(0, min(100, int(value))) for value in line.decode('ascii').strip().split(';') if value]
    except (UnicodeDecodeError, ValueError):
        return None
    return values[:BARS] if len(values) >= BARS else None


def render(values):
    values = list(values[:BARS]) + [0] * max(0, BARS - len(values))
    return ''.join(GLYPHS[min(len(GLYPHS) - 1, max(0, int(value)) * len(GLYPHS) // 100)] for value in values)


def emit(text):
    sys.stdout.write(json.dumps({'text': text, 'class': 'idle' if text == SILENT else 'playing'}) + '\n')
    sys.stdout.flush()


STOP = False
PROCESS = None


def _stop(*_):
    global STOP
    STOP = True
    if PROCESS and PROCESS.poll() is None:
        PROCESS.terminate()


def main():
    global PROCESS
    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    if not shutil.which('cava'):
        emit(SILENT)
        return 0
    runtime = Path(os.getenv('XDG_RUNTIME_DIR', tempfile.gettempdir()))
    fd, path = tempfile.mkstemp(prefix='homelet-equalizer-', suffix='.conf', dir=runtime)
    PROCESS = None
    try:
        with os.fdopen(fd, 'w') as stream:
            stream.write(config_text())
        PROCESS = subprocess.Popen(
            ['cava', '-p', path], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
        )
        os.set_blocking(PROCESS.stdout.fileno(), False)
        buffer = b''
        last = time.monotonic()
        current = None
        while not STOP:
            try:
                ready, _, _ = select.select([PROCESS.stdout.fileno()], [], [], 1.0)
            except InterruptedError:
                continue
            if not ready:
                if PROCESS.poll() is not None:
                    break
                if current != SILENT and time.monotonic() - last > 1.5:
                    emit(SILENT)
                    current = SILENT
                continue
            try:
                chunk = os.read(PROCESS.stdout.fileno(), 65536)
            except BlockingIOError:
                continue
            if not chunk:
                break
            buffer += chunk
            lines = buffer.split(b'\n')
            buffer = lines.pop()[-4096:]
            for line in lines:
                values = parse_frame(line)
                if values is None:
                    continue
                text = render(values)
                last = time.monotonic()
                if text != current:
                    emit(text)
                    current = text
    finally:
        if PROCESS and PROCESS.poll() is None:
            PROCESS.terminate()
            try:
                PROCESS.wait(timeout=1)
            except subprocess.TimeoutExpired:
                PROCESS.kill()
                PROCESS.wait()
        if PROCESS:
            PROCESS.stdout.close()
        Path(path).unlink(missing_ok=True)
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except BrokenPipeError:
        raise SystemExit(0) from None
