"""CAVA reads only the default output monitor, never a microphone."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from gi.repository import GLib

class Spectrum:
    def __init__(self,changed):
        self.changed=changed;self.values=[0]*24;self.process=None;self.watch=None
        self.config=None;self.buffer=b'';self.source=None;self.error=''

    def sync(self,wanted):
        if not wanted:self.stop();return
        try:
            if not shutil.which('cava'):raise RuntimeError('Install cava to enable audio')
            source=subprocess.check_output(['pactl','get-default-sink'],text=True,timeout=2).strip()+'.monitor'
            if not re.fullmatch(r'[A-Za-z0-9_.:-]+',source):raise RuntimeError('Unsupported output name')
            if self.process and self.process.poll() is None and self.source==source:return
            self.stop();self.source=source
            fd,path=tempfile.mkstemp(prefix='homelet-spectrum-',suffix='.conf',dir=os.getenv('XDG_RUNTIME_DIR'))
            self.config=Path(path)
            with os.fdopen(fd,'w') as f:
                f.write('[general]\nframerate = 30\nbars = 24\nsleep_timer = 2\n[input]\nmethod = pulse\nsource = '+source+'\n[output]\nmethod = raw\nraw_target = /dev/stdout\ndata_format = ascii\nascii_max_range = 100\nchannels = mono\n')
            self.process=subprocess.Popen(['cava','-p',path],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
            os.set_blocking(self.process.stdout.fileno(),False)
            self.watch=GLib.io_add_watch(self.process.stdout,GLib.IO_IN|GLib.IO_HUP|GLib.IO_ERR,self.read)
            self.error='';self.changed()
        except (OSError,RuntimeError,subprocess.SubprocessError) as exc:
            self.stop();self.error=str(exc);self.changed()

    def read(self,stream,condition):
        if condition & (GLib.IO_HUP|GLib.IO_ERR):
            self.watch=None;self.error='Audio output unavailable';self.values=[0]*24;self.changed();return False
        try:chunk=os.read(stream.fileno(),65536)
        except BlockingIOError:return True
        self.buffer+=chunk
        lines=self.buffer.split(b'\n');self.buffer=lines.pop()[-4096:]
        if lines:
            try:
                values=[max(0,min(100,int(v))) for v in lines[-1].split(b';') if v][:24]
                if len(values)==24 and values!=self.values:self.values=values;self.changed()
            except ValueError:pass
        return True

    def stop(self):
        if self.watch is not None:GLib.source_remove(self.watch);self.watch=None
        if self.process:
            if self.process.poll() is None:
                self.process.terminate()
                try:self.process.wait(timeout=1)
                except subprocess.TimeoutExpired:self.process.kill();self.process.wait()
            self.process.stdout.close();self.process=None
        if self.config:self.config.unlink(missing_ok=True);self.config=None
        self.values=[0]*24;self.buffer=b''
