"""Validated, normalized desktop layouts; separate from shipped configuration."""
import json
import math
import os
from pathlib import Path
import tempfile
import uuid

STATE = Path(os.getenv('XDG_STATE_HOME', Path.home()/'.local/state'))/'homelet/widgets.json'
KINDS = ('weather','clock','visualizer')


def normalize(item):
    if not isinstance(item,dict) or item.get('kind') not in KINDS: return None
    try:
        x,y,w,h=(float(item.get(k,v)) for k,v in zip(('x','y','w','h'),(.1,.15,.2,.25)))
        if not all(math.isfinite(v) for v in (x,y,w,h)):return None
    except (ValueError,TypeError):return None
    w=max(.02,min(.95,w));h=max(.02,min(.9,h))
    return {'id':str(item.get('id') or uuid.uuid4().hex),'kind':item['kind'],
            'x':max(0,min(1-w,x)),'y':max(0,min(1-h,y)),'w':w,'h':h}


def load():
    try:
        raw=json.loads(STATE.read_text())
        if not isinstance(raw,dict) or not isinstance(raw.get('monitors'),dict):return {}
        return {name:[clean for item in items[:32] if (clean:=normalize(item))]
                for name,items in raw['monitors'].items() if isinstance(name,str) and isinstance(items,list)}
    except (OSError,ValueError):return {}


def save_monitor(name,items):
    data=load();data[name]=[clean for item in items[:32] if (clean:=normalize(item))]
    STATE.parent.mkdir(parents=True,exist_ok=True)
    fd,temp=tempfile.mkstemp(dir=STATE.parent,prefix='.widgets-')
    try:
        with os.fdopen(fd,'w') as f:json.dump({'version':1,'monitors':data},f,indent=2)
        os.replace(temp,STATE)
    finally:Path(temp).unlink(missing_ok=True)
