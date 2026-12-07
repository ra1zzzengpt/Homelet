"""Local wallpaper preferences, discovery and atomic image selection."""
import fcntl
import json
import sys
from contextlib import contextmanager
import os
from pathlib import Path
import tempfile

EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.bmp'}
STATE = Path(os.getenv('XDG_STATE_HOME', Path.home()/'.local/state'))/'homelet/wallpaper'
DEFAULT = Path(__file__).with_name('wallpaper.png')
EFFECTS = {'original': 'Original', 'mono': 'Black & white', 'theme': 'Theme colors'}


def read_settings():
    try:
        data = json.loads((STATE/'settings.json').read_text())
        if not isinstance(data, dict): raise ValueError('Invalid preferences')
    except (OSError, ValueError):
        data = {}
    folders = data.get('folders', [str(Path.home()/'Pictures/Wallpapers')])
    if not isinstance(folders, list): folders = [str(Path.home()/'Pictures/Wallpapers')]
    favorites = data.get('favorites', [])
    if not isinstance(favorites, list): favorites = []
    return {'folders': [p for p in folders if isinstance(p, str)],
            'favorites': [p for p in favorites if isinstance(p, str)],
            'selected': data.get('selected', str(DEFAULT)),
            'effect': data.get('effect') if data.get('effect') in EFFECTS else 'theme'}


def save_settings(data):
    STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, name = tempfile.mkstemp(dir=STATE, prefix='.settings-')
    try:
        with os.fdopen(fd, 'w') as f: json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(name, STATE/'settings.json')
    finally:
        Path(name).unlink(missing_ok=True)


def discover(data):
    paths = {DEFAULT.resolve()}
    for folder in data['folders']:
        try:
            paths.update(p.resolve() for p in Path(folder).expanduser().iterdir()
                         if p.is_file() and p.suffix.lower() in EXTENSIONS)
        except OSError:
            continue
    return sorted(paths, key=lambda p: (p != DEFAULT.resolve(), p.name.casefold(), str(p)))


@contextmanager
def image_lock():
    STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (STATE/'.image.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def atomic_image(pixbuf, target):
    fd, name = tempfile.mkstemp(dir=STATE, prefix='.wallpaper-', suffix='.png'); os.close(fd)
    try:
        pixbuf.savev(name, 'png', [], [])
        os.replace(name, target)
    finally:
        Path(name).unlink(missing_ok=True)


def load_image(path, size=5120):
    import gi
    gi.require_version('GdkPixbuf', '2.0')
    from gi.repository import GdkPixbuf
    info = GdkPixbuf.Pixbuf.get_file_info(str(path))
    if not info or not info[0] or info[1] * info[2] > 80_000_000:
        raise ValueError('Unsupported image or image larger than 80 megapixels')
    size=min(size,max(info[1],info[2]))
    return GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path), size, size, True).apply_embedded_orientation()


def palette_colors():
    folder=str(Path(__file__).resolve().parents[2]/'waybar')
    if folder not in sys.path:sys.path.insert(0,folder)
    import palettes
    return palettes.PALETTES[palettes.selected()]


def transform(pixbuf, effect, colors=None):
    """Luminance LUTs in C-backed byte operations; never modify the original."""
    if effect not in EFFECTS: raise ValueError('Unknown wallpaper effect')
    if effect == 'original': return pixbuf
    from gi.repository import GdkPixbuf, GLib
    gray = pixbuf.copy(); pixbuf.saturate_and_pixelate(gray, 0, False)
    if effect == 'mono': return gray
    colors = colors or palette_colors()
    # Monochrome really is monochrome, with the original luminance preserved.
    if colors[3][1:3].lower() == colors[3][3:5].lower() == colors[3][5:7].lower(): return gray
    rgb = lambda value: tuple(int(value[i:i+2],16) for i in (1,3,5))
    stops = [(0,(0,0,0)), (32,rgb(colors[1])), (192,rgb(colors[3])), (255,rgb(colors[4]))]
    tables = [bytearray(256) for _ in range(3)]
    for (lo,a),(hi,b) in zip(stops,stops[1:]):
        for value in range(lo,hi+1):
            for channel in range(3):tables[channel][value]=round(a[channel]+(b[channel]-a[channel])*(value-lo)/(hi-lo))
    width,height,n=gray.get_width(),gray.get_height(),gray.get_n_channels()
    stride=gray.get_rowstride();raw=gray.get_pixels()
    packed=b''.join(raw[y*stride:y*stride+width*n] for y in range(height))
    output=bytearray(packed)
    for channel in range(3):output[channel::n]=packed[channel::n].translate(bytes(tables[channel]))
    return GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(bytes(output)),GdkPixbuf.Colorspace.RGB,gray.get_has_alpha(),8,width,height,width*n)


def apply_image(path, effect=None):
    path = Path(path).resolve()
    with image_lock():
        data = read_settings(); mode = effect or data['effect']
        source = load_image(path)
        rendered = transform(source, mode)
        # Independent untouched copy survives deleting the original file.
        atomic_image(source, STATE/'source.png')
        atomic_image(rendered, STATE/'current.png')
        data=read_settings();data.update(selected=str(path),effect=mode); save_settings(data)


def refresh_effect(effect=None):
    with image_lock():
        data = read_settings(); mode = effect or data['effect']
        if mode not in EFFECTS: raise ValueError('Unknown wallpaper effect')
        source = STATE/'source.png'
        if not source.exists():
            # Migrate old installs from the current visible wallpaper, not a new default.
            source = STATE/'current.png' if (STATE/'current.png').exists() else DEFAULT
        pixbuf = load_image(source)
        rendered = transform(pixbuf, mode)
        if not (STATE/'source.png').exists():atomic_image(pixbuf, STATE/'source.png')
        atomic_image(rendered, STATE/'current.png')
        data=read_settings();data['effect'] = mode; save_settings(data)


if __name__ == '__main__':
    refresh_effect()
