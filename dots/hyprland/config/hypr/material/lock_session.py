#!/usr/bin/env python3
"""Start real locking immediately; artwork is an independent, disposable worker."""
import fcntl
import os
from pathlib import Path
import subprocess
import sys


def main():
    runtime=Path(os.environ['XDG_RUNTIME_DIR'])/'homelet-lock'
    runtime.mkdir(exist_ok=True,mode=0o700)
    with (runtime/'session.lock').open('w') as guard:
        try:fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return 0
        custom=Path.home()/'.local/lib/homelet/hyprlock'
        modern=custom.with_name('lock-widgets-v1').exists()
        args=sys.argv[1:];worker=None;result=127
        for binary,config in [(custom,runtime/('lock.conf' if modern else 'fallback.conf')),(Path('/usr/bin/hyprlock'),runtime/'fallback.conf')]:
            if not binary.is_file() or not os.access(binary,os.X_OK):continue
            options=[] if '-c' in args or '--config' in args or not config.exists() else ['-c',str(config)]
            try:locker=subprocess.Popen([str(binary),*options,*args])
            except OSError:continue
            if worker is None and (runtime/'jobs.json').exists():
                try:
                    with (runtime/'widgets.log').open('w') as log:
                        worker=subprocess.Popen([sys.executable,str(Path(__file__).with_name('lock_widgets.py')),str(os.getpid())],stdout=subprocess.DEVNULL,stderr=log)
                except OSError:pass # Artwork failure must never interfere with authentication.
            result=locker.wait()
            if result==0:break
        if worker:
            worker.terminate()
            try:worker.wait(timeout=3)
            except subprocess.TimeoutExpired:worker.kill();worker.wait()
        return result

if __name__=='__main__':raise SystemExit(main())
