"""Local wallpaper preferences, discovery and atomic image selection."""
import json
import os
from pathlib import Path
import tempfile

EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.bmp'}
STATE = Path(os.getenv('XDG_STATE_HOME', Path.home()/'.local/state'))/'homelet/wallpaper'
DEFAULT = Path(__file__).with_name('wallpaper.png')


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
            'selected': data.get('selected', str(DEFAULT))}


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


def apply_image(path):
    import gi
    gi.require_version('GdkPixbuf', '2.0')
    from gi.repository import GdkPixbuf
    path = Path(path).resolve()
    info = GdkPixbuf.Pixbuf.get_file_info(str(path))
    if not info or not info[0] or info[1] * info[2] > 80_000_000:
        raise ValueError('Unsupported image or image larger than 80 megapixels')
    # Store an independent copy: moving/removing the source must not lose the wallpaper.
    pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path), 5120, 5120, True).apply_embedded_orientation()
    STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, name = tempfile.mkstemp(dir=STATE, prefix='.wallpaper-', suffix='.png'); os.close(fd)
    try:
        pixbuf.savev(name, 'png', [], [])
        os.replace(name, STATE/'current.png')
    finally:
        Path(name).unlink(missing_ok=True)
    data = read_settings(); data['selected'] = str(path); save_settings(data)
