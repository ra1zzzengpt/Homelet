"""Validated, normalized desktop layouts; separate from shipped configuration."""
import json
import math
import os
from pathlib import Path
import tempfile
import uuid

STATE = Path(os.getenv('XDG_STATE_HOME', Path.home()/'.local/state'))/'homelet/widgets.json'
SPECS = {
    'weather': ('Weather',300,190), 'clock': ('Bubble clock',260,300),
    'visualizer': ('Equalizer',360,170), 'cpu': ('CPU',280,170),
    'gpu': ('GPU',300,170), 'memory': ('Memory',280,170),
    'disk': ('Storage',280,170), 'battery': ('Battery',240,150),
    'sparkles': ('Live · Sparkles',180,180), 'bloom': ('Live · Bloom',180,180),
    'orbit': ('Live · Orbit',180,180), 'clover': ('Live · Clover',180,180),
    'ribbon': ('Live · Ribbon',180,180), 'constellation': ('Live · Constellation',220,180),
    'comet': ('Live · Comet',180,180), 'pinwheel': ('Live · Pinwheel',180,180), 'ripple': ('Live · Ripple',180,180),
    'cookie4': ('Live · Cookie 4',180,180), 'cookie6': ('Live · Cookie 6',180,180),
    'cookie7': ('Live · Cookie 7',180,180), 'cookie9': ('Live · Cookie 9',180,180),
    'cookie12': ('Live · Cookie 12',180,180), 'puffy': ('Live · Puffy',180,180),
    'sunny': ('Live · Sunny',180,180),
    'diamond': ('Shape · Diamond',180,180), 'soft_diamond': ('Shape · Soft diamond',180,180),
    'hexagon': ('Shape · Hexagon',180,180), 'triangle': ('Shape · Triangle',180,180),
    'arch': ('Shape · Arch',180,180), 'burst': ('Shape · Starburst',180,180), 'heart': ('Shape · Heart',180,180),
}
LOCK_SPECS={'password': ('Password',320,60), 'date': ('Date',320,36),
            'user': ('User / keyboard layout',320,32), 'hint': ('Unlock hint',320,30)}
ALL_SPECS={**SPECS,**LOCK_SPECS}
KINDS = tuple(ALL_SPECS)
MIN_SCALE, MAX_SCALE = .7, 2.0


def fit(item,screen):
    """Keep old normalized positions, but constrain pixel aspect and readable scale."""
    item=dict(item);sw,sh=screen;_,bw,bh=ALL_SPECS[item['kind']]
    maximum=min(MAX_SCALE,sw/bw,sh/bh)
    scale=min(maximum,max(min(MIN_SCALE,maximum),item['w']*sw/bw))
    item['w'],item['h']=bw*scale/sw,bh*scale/sh
    item['x']=max(0,min(1-item['w'],item['x']))
    item['y']=max(0,min(1-item['h'],item['y']))
    return item


def resize(item,screen,dx,dy):
    """Project a diagonal drag onto a single scale; never stretch axes independently."""
    item=fit(item,screen);sw,sh=screen;_,bw,bh=ALL_SPECS[item['kind']]
    scale=item['w']*sw/bw+(dx*bw+dy*bh)/(bw*bw+bh*bh)
    maximum=min(MAX_SCALE,(1-item['x'])*sw/bw,(1-item['y'])*sh/bh)
    scale=max(min(MIN_SCALE,maximum),min(maximum,scale))
    item['w'],item['h']=bw*scale/sw,bh*scale/sh
    return item


def normalize(item):
    if not isinstance(item,dict) or item.get('kind') not in KINDS: return None
    try:
        x,y,w,h=(float(item.get(k,v)) for k,v in zip(('x','y','w','h'),(.1,.15,.2,.25)))
        rotation=float(item.get('rotation',0))
        if not all(math.isfinite(v) for v in (x,y,w,h,rotation)):return None
    except (ValueError,TypeError):return None
    w=max(.02,min(.95,w));h=max(.02,min(.9,h))
    return {'id':str(item.get('id') or uuid.uuid4().hex),'kind':item['kind'],
            'x':max(0,min(1-w,x)),'y':max(0,min(1-h,y)),'w':w,'h':h,
            'rotation':round(rotation%360,1)}


def load(path=None):
    path=path or STATE
    try:
        raw=json.loads(path.read_text())
        if not isinstance(raw,dict) or not isinstance(raw.get('monitors'),dict):return {}
        return {name:[clean for item in items[:32] if (clean:=normalize(item))]
                for name,items in raw['monitors'].items() if isinstance(name,str) and isinstance(items,list)}
    except (OSError,ValueError):return {}


def save_monitor(name,items,path=None):
    path=path or STATE
    data=load(path);data[name]=[clean for item in items[:32] if (clean:=normalize(item))]
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,temp=tempfile.mkstemp(dir=path.parent,prefix='.widgets-')
    try:
        with os.fdopen(fd,'w') as f:json.dump({'version':1,'monitors':data},f,indent=2)
        os.replace(temp,path)
    finally:Path(temp).unlink(missing_ok=True)
