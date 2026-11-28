"""Session-local timer/stopwatch state. systemd delivers timer notifications."""
import json
import math
import os
import subprocess
import tempfile
import time
import uuid
from pathlib import Path


def duration_text(seconds):
    seconds = max(0, int(seconds))
    hours, rest = divmod(seconds, 3600)
    minutes, seconds = divmod(rest, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02}"


def execute(args, allow_missing=False):
    result = subprocess.run(args, capture_output=True, text=True, timeout=10)
    if result.returncode and not (allow_missing and result.returncode == 5):
        raise RuntimeError(result.stderr.strip() or "Timer command failed")


class Timekeeper:
    def __init__(self):
        self.path = Path(os.environ['XDG_RUNTIME_DIR']) / 'minimal-hyprland' / 'timekeeper.json'
        self.data = {'timer': None, 'stopwatch': {'elapsed': 0, 'started': None}}
        try:
            self.data.update(json.loads(self.path.read_text()))
        except FileNotFoundError:
            pass

    def save(self):
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode='w', dir=self.path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(self.data, stream)
        try:
            temporary.replace(self.path)
        finally:
            temporary.unlink(missing_ok=True)

    def remaining(self):
        timer = self.data['timer']
        return max(0, math.ceil(timer['deadline'] - time.time())) if timer else 0

    def start_timer(self, seconds):
        if not 1 <= seconds <= 86400:
            raise ValueError('Choose a duration between 1 second and 24 hours.')
        if self.remaining():
            raise ValueError('Cancel the current timer before starting another.')
        deadline = math.ceil(time.time() + seconds)
        unit = 'minimal-hyprland-timer-' + uuid.uuid4().hex
        execute(['systemd-run', '--user', '--quiet', '--collect', '--unit=' + unit,
                 '--on-calendar=@' + str(deadline), '--timer-property=AccuracySec=1s',
                 '--timer-property=WakeSystem=false', '--', '/usr/bin/notify-send',
                 '--app-name=Timer', '--expire-time=10000', 'Timer finished',
                 f'Your {duration_text(seconds)} timer is complete.'])
        previous = self.data['timer']
        self.data['timer'] = {'deadline': deadline, 'unit': unit}
        try:
            self.save()
        except OSError:
            execute(['systemctl', '--user', 'stop', unit + '.timer', unit + '.service'])
            self.data['timer'] = previous
            raise

    def cancel_timer(self):
        timer = self.data['timer']
        if timer:
            execute(['systemctl', '--user', 'stop', timer['unit'] + '.timer', timer['unit'] + '.service'], allow_missing=True)
        self.data['timer'] = None
        self.save()

    def elapsed(self):
        watch = self.data['stopwatch']
        extra = time.clock_gettime(time.CLOCK_BOOTTIME) - watch['started'] if watch['started'] is not None else 0
        return watch['elapsed'] + max(0, extra)

    def toggle_stopwatch(self):
        watch = self.data['stopwatch']
        if watch['started'] is None:
            watch['started'] = time.clock_gettime(time.CLOCK_BOOTTIME)
        else:
            watch['elapsed'] = self.elapsed()
            watch['started'] = None
        self.save()

    def reset_stopwatch(self):
        self.data['stopwatch'] = {'elapsed': 0, 'started': None}
        self.save()
