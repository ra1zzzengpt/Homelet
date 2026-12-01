#!/usr/bin/env python3
"""Validate and package the resource-only theme. No third-party dependencies."""
import io
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
src = root / 'src'
theme = json.loads((src / 'Monochrome.theme.json').read_text())
plugin = ET.parse(src / 'META-INF/plugin.xml').getroot()
scheme = ET.parse(src / theme['editorScheme'].lstrip('/')).getroot()
assert theme['parentTheme'] == 'Islands Dark'
assert scheme.attrib['parent_scheme'] == 'Darcula'
assert scheme.attrib['name'] == theme['name']
assert plugin.find('extensions/themeProvider').attrib['path'] == '/Monochrome.theme.json'
for color in theme['colors'].values():
    assert re.fullmatch(r'#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?', color), color
# Bundled schemes must use a base scheme, not another bundled scheme.
assert scheme.find("attributes/option[@name='TEXT']/value/option[@name='BACKGROUND']").get('value') == '121212'
jar = io.BytesIO()
with ZipFile(jar, 'w', ZIP_DEFLATED) as archive:
    for file in sorted(src.rglob('*')):
        if file.is_file():
            archive.write(file, file.relative_to(src))
destination = root / 'dist' / 'Monochrome-Dark-RustRover.zip'
destination.parent.mkdir(exist_ok=True)
import_file = destination.parent / 'Monochrome-Dark-RustRover.icls'
import_file.write_bytes((src / 'Monochrome.xml').read_bytes())
ET.parse(import_file)
with ZipFile(destination, 'w', ZIP_DEFLATED) as archive:
    archive.writestr('MonochromeRustRover/lib/monochrome-rustrover.jar', jar.getvalue())
with ZipFile(destination) as archive:
    assert archive.testzip() is None
    with ZipFile(io.BytesIO(archive.read('MonochromeRustRover/lib/monochrome-rustrover.jar'))) as inner:
        assert inner.testzip() is None
print(f"Built {destination} (version {plugin.findtext('version')})")
