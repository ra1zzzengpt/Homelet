#!/usr/bin/env python3
"""Generate original geometric Material-inspired artwork; no external assets."""
import math
from pathlib import Path
import subprocess
import shutil

ROOT = Path(__file__).resolve().parents[1] / 'config'

def flower(cx, cy, radius, lobes, depth, color, rotation=0):
    points = []
    for i in range(720):
        a = math.tau * i / 720
        r = radius * (1 - depth + depth * math.cos(lobes*a))
        points.append(f'{cx+r*math.cos(a+rotation):.2f},{cy+r*math.sin(a+rotation):.2f}')
    return f'<polygon points="{" ".join(points)}" fill="{color}"/>'

def svg(width, height, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">{body}</svg>\n'

def main():
    # Deliberately quiet behind windows; the empty central field also supports
    # the centered authentication UI without putting artwork under its text.
    body = '<rect width="2880" height="1920" fill="#131313"/>'
    body += '<path d="M0 0H1580C1400 120 1360 410 970 490S260 380 0 750Z" fill="#1d1d1d"/>'
    body += '<path d="M2880 620C2560 540 2390 840 2460 1110S2470 1740 1940 1920H2880Z" fill="#232323"/>'
    body += flower(2470, 1490, 570, 8, .12, '#353535', -.15)
    body += flower(2470, 1490, 355, 8, .11, '#686868', -.15)
    body += '<circle cx="2470" cy="1490" r="160" fill="#a9a9a9"/>'
    body += '<rect x="-160" y="1360" width="900" height="360" rx="180" fill="#3a3a3a" transform="rotate(-28 250 1540)"/>'
    body += '<rect x="-100" y="1445" width="650" height="190" rx="95" fill="#656565" transform="rotate(-28 250 1540)"/>'
    body += flower(2540, 240, 135, 4, .16, '#c5c5c5', .3)
    body += '<circle cx="2280" cy="430" r="42" fill="#b6b6b6"/>'
    target = ROOT / 'hypr/material/wallpaper.svg'
    target.write_text(svg(2880, 1920, body))
    subprocess.run(['rsvg-convert', str(target), '-o', str(target.with_suffix('.png'))], check=True)
    petal = svg(40, 40, flower(20, 20, 19, 8, .1, '#c5c5c5'))
    (ROOT / 'waybar/petal.svg').write_text(petal)
    (ROOT / 'waybar/occupied.svg').write_text(svg(40, 40, flower(20, 20, 18, 4, .12, '#3d3d3d', .2)))
    (ROOT / 'waybar/occupied-alt.svg').write_text(svg(40, 40, flower(20, 20, 18, 6, .08, '#3d3d3d')))
    # The same motif can be embedded by Hyprlock and SDDM without dependencies.
    badge = ROOT / 'hypr/material/petal.svg'
    badge.write_text(svg(320, 320, flower(160, 160, 158, 8, .10, '#2d2d2d')))
    subprocess.run(['rsvg-convert', str(badge), '-o', str(badge.with_suffix('.png'))], check=True)

    for name in ('wallpaper.png', 'petal.png'):
        shutil.copyfile(ROOT / 'hypr/material' / name, ROOT / 'sddm/minimal-hyprland' / name)

if __name__ == '__main__':
    main()
