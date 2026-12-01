#!/usr/bin/env python3
"""Install only the supplied CSS; preserve existing profile styles and backups."""
import argparse
from datetime import datetime
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parent
BEGIN = '/* BEGIN FIREFOX MONOCHROME DARK */'
END = '/* END FIREFOX MONOCHROME DARK */'
MARKER = '.firefox-monochrome-managed'
IMPORTS = {
    'userChrome.css': '@import url("firefox-monochrome/browser.css");',
    'userContent.css': '@import url("firefox-monochrome/pages.css");\n@import url("firefox-monochrome/google.css");\n@import url("firefox-monochrome/github.css");\n@import url("firefox-monochrome/youtube.css");\n@import url("firefox-monochrome/chatgpt.css");',
}

def strip_block(text):
    if (BEGIN in text) != (END in text):
        raise ValueError('Incomplete Monochrome import block; restore it before continuing.')
    return re.sub(re.escape(BEGIN) + r'.*?' + re.escape(END) + r'\n?', '', text, flags=re.S)

def add_block(text, imports):
    text = strip_block(text)
    block = BEGIN + '\n' + imports + '\n' + END + '\n'
    # @import must precede ordinary rules and @namespace, but follow @charset.
    charset = re.match(r'^(?:\ufeff)?@charset\s+"[^"]+";[^\S\n]*\n?', text)
    pos = charset.end() if charset else (1 if text.startswith('\ufeff') else 0)
    return text[:pos] + block + text[pos:]

def atomic_write(path, text):
    temporary = path.with_name(path.name + '.monochrome-tmp')
    with temporary.open('w', encoding='utf-8', newline='') as stream:
        stream.write(text)
    temporary.replace(path)

def install(profile, uninstall=False):
    profile = profile.expanduser().resolve()
    if not profile.is_dir() or not (profile/'prefs.js').is_file():
        raise ValueError('Choose an existing Firefox profile folder containing prefs.js (about:support).')
    chrome = profile/'chrome'
    managed = chrome/'firefox-monochrome'
    if chrome.is_symlink() or managed.is_symlink():
        raise ValueError('Symlinked chrome/firefox-monochrome directories require manual installation.')
    if managed.exists() and not (managed/MARKER).is_file():
        raise ValueError('chrome/firefox-monochrome already exists and is not managed by this installer.')
    before, after = {}, {}
    for name, imports in IMPORTS.items():
        path = chrome/name
        if path.is_symlink():
            raise ValueError(f'{path} is a symlink; use manual installation.')
        if path.exists():
            with path.open(encoding='utf-8', newline='') as stream:
                before[name] = stream.read()
        else:
            before[name] = ''
        after[name] = strip_block(before[name]) if uninstall else add_block(before[name], imports)
    # All source reads and profile checks finish before any write.
    sources = {p.name: p.read_text(encoding='utf-8') for p in (ROOT/'chrome/firefox-monochrome').glob('*.css')}
    required = {'browser.css', 'pages.css', 'google.css', 'github.css', 'youtube.css', 'chatgpt.css'}
    if not uninstall and set(sources) != required:
        raise ValueError('Incomplete theme package: expected browser, pages, google, github, youtube and chatgpt CSS.')
    chrome.mkdir(exist_ok=True)
    backup = chrome/'firefox-monochrome-backups'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    backup.mkdir(parents=True)
    for name in IMPORTS:
        if (chrome/name).exists(): shutil.copy2(chrome/name, backup/name)
    if managed.exists(): shutil.copytree(managed, backup/'firefox-monochrome')
    if not uninstall:
        managed.mkdir(exist_ok=True)
        for name, text in sources.items(): atomic_write(managed/name, text)
        (managed/MARKER).write_text('Monochrome Dark for Firefox\n')
    for name, text in after.items():
        if text or (chrome/name).exists(): atomic_write(chrome/name, text)
    if uninstall and managed.exists(): shutil.rmtree(managed)
    print(('Removed' if uninstall else 'Installed') + f' Monochrome Dark: {profile}')
    print(f'Backups: {backup}')
    if not uninstall:
        print('Set toolkit.legacyUserProfileCustomizations.stylesheets=true in about:config, then restart Firefox.')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profile', type=Path, help='Profile folder shown in Firefox about:support; close Firefox first.')
    parser.add_argument('--uninstall', action='store_true', help='Remove managed styles, preserve other CSS.')
    args = parser.parse_args()
    try:
        install(args.profile, args.uninstall)
    except (OSError, ValueError) as error:
        parser.exit(1, f'Error: {error}\n')
