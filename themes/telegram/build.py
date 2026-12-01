#!/usr/bin/env python3
"""Build Telegram Desktop and Android themes. Python standard library only."""
import json
from pathlib import Path
import re
import struct
import zlib
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent

def read(name):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f'Duplicate key: {key}')
            result[key] = value
        return result
    return json.loads((ROOT / 'src' / name).read_text(), object_pairs_hook=unique)

palette = read('palette.json')
def resolve(value):
    value = palette[value[1:]] if value.startswith('@') else value
    if not re.fullmatch(r'#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?', value):
        raise ValueError(f'Invalid RGBA color: {value}')
    return value.upper()

def colors(name):
    data = read(name)
    assert all(re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*', key) for key in data)
    return {key: resolve(value) for key, value in data.items()}

def android_color(rgba):
    # Desktop: RRGGBBAA. Android: signed 32-bit AARRGGBB.
    alpha = rgba[7:9] if len(rgba) == 9 else 'FF'
    unsigned = int(alpha + rgba[1:7], 16)
    return unsigned - (1 << 32) if unsigned >= (1 << 31) else unsigned

def png_background(color, width=640, height=640):
    rgb = bytes.fromhex(color[1:7])
    def chunk(kind, payload):
        return (struct.pack('>I', len(payload)) + kind + payload
                + struct.pack('>I', zlib.crc32(kind + payload) & 0xffffffff))
    pixels = (b'\x00' + rgb * width) * height
    return (b'\x89PNG\r\n\x1a\n'
            + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(pixels)) + chunk(b'IEND', b''))

def luminance(h):
    c = [int(h[i:i+2], 16) / 255 for i in (1, 3, 5)]
    return sum(w * (v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4)
               for w, v in zip((.2126, .7152, .0722), c))

def contrast(fg, bg):
    low, high = sorted((luminance(fg), luminance(bg)))
    return (high+.05)/(low+.05)

if __name__ == '__main__':
    desktop, android = colors('desktop.json'), colors('android.json')
    for name in ('incoming', 'outgoing', 'panel', 'background'):
        assert contrast(palette['text'], palette[name]) >= 7
        assert contrast(palette['muted'], palette[name]) >= 4.5
    for fg, bg in [('activeButtonFg','activeButtonBg'),
                   ('dialogsUnreadFgActive','dialogsUnreadBgActive'),
                   ('historyTextInFg','msgInBg'),('historyTextOutFg','msgOutBg')]:
        assert contrast(desktop[fg], desktop[bg]) >= 4.5, (fg, bg)
    assert desktop['windowBg'] == android['chat_wallpaper'] == palette['background']
    assert desktop['msgInBg'] == android['chat_inBubble']
    assert desktop['msgOutBg'] == android['chat_outBubble']
    desktop_text = '// Monochrome Dark 1.0 — Telegram Desktop\n' + ''.join(
        f'{k}: {v};\n' for k, v in sorted(desktop.items()))
    android_text = ''.join(f'{k}={android_color(v)}\n' for k,v in sorted(android.items()))
    # Verify channel order and alpha survive conversion to Android's format.
    for key, line in zip(sorted(android), android_text.splitlines()):
        argb = int(line.split('=')[1]) & 0xffffffff
        rgba = android[key]
        assert argb & 0xffffff == int(rgba[1:7],16)
        assert argb >> 24 == (int(rgba[7:9],16) if len(rgba)==9 else 255)
    dist = ROOT / 'dist'
    dist.mkdir(exist_ok=True)
    wallpaper = png_background(palette['background'])
    (dist/'background.png').write_bytes(wallpaper)
    (dist/'Monochrome-Dark.tdesktop-palette').write_text(desktop_text)
    (dist/'Monochrome-Dark.attheme').write_text(android_text)
    (dist/'Monochrome-Dark-Android-1.1.attheme').write_text(android_text)
    theme = dist/'Monochrome-Dark.tdesktop-theme'
    with ZipFile(theme, 'w', ZIP_DEFLATED) as archive:
        archive.writestr('colors.tdesktop-theme', desktop_text)
        archive.writestr('background.png', wallpaper)
    with ZipFile(theme) as archive:
        assert archive.testzip() is None
        assert set(archive.namelist()) == {'colors.tdesktop-theme','background.png'}
        assert archive.read('background.png') == wallpaper
    print(f'Built Desktop ({len(desktop)} colors) and Android ({len(android)} colors).')
    print('Passed: formats, archive integrity, ARGB conversion, cross-platform palette and text contrast.')
