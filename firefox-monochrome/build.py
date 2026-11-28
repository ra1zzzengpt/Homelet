#!/usr/bin/env python3
"""Package the Firefox CSS theme without external dependencies."""
from pathlib import Path
import re
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
files = sorted((root/'chrome').rglob('*.css'))
assert len(files) == 5, 'Incomplete theme source'
for file in files:
    text = file.read_text()
    assert text.count('{') == text.count('}'), f'Unbalanced CSS blocks: {file}'
    for imported in re.findall(r'@import url\("([^"]+)"\)', text):
        assert (file.parent/imported).is_file(), imported
files += [root/name for name in ('install.py', 'README.md', 'build.py')]
output = root/'dist/Monochrome-Dark-Firefox.zip'
output.parent.mkdir(exist_ok=True)
with ZipFile(output, 'w', ZIP_DEFLATED) as archive:
    for file in files:
        archive.write(file, Path('Monochrome-Dark-Firefox')/file.relative_to(root))
with ZipFile(output) as archive:
    assert archive.testzip() is None
print(f'Built {output} ({len(files)} files)')
