#!/usr/bin/env python3
"""Run calendar and sound mode tests without Android or network access."""
import importlib.util
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('builder', root/'build.py')
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
jdk = builder.java_home()
with tempfile.TemporaryDirectory(prefix='devwidgets-tests-') as out:
    subprocess.run([str(jdk/'bin/javac'), '--release', '8', '-encoding', 'UTF-8', '-d', out,
        *[str(root/'app/src/main/java/local/monochrome/widget'/name) for name in ('Contributions.java', 'SoundLevels.java', 'SoundSession.java', 'UserConfig.java')],
        str(root/'tests/UserConfigTest.java'),
        str(root/'tests/SoundSessionTest.java'),
        str(root/'tests/ContributionsTest.java')], check=True)
    subprocess.run([str(jdk/'bin/java'), '-cp', out, 'local.monochrome.widget.ContributionsTest'], check=True)
    subprocess.run([str(jdk/'bin/java'), '-cp', out, 'local.monochrome.widget.SoundSessionTest'], check=True)
    subprocess.run([str(jdk/'bin/java'), '-cp', out, 'local.monochrome.widget.UserConfigTest'], check=True)
    subprocess.run([str(jdk/'bin/javac'), '--release', '8', '-encoding', 'UTF-8', '-d', out,
        *[str(root/'app/src/main/java/local/monochrome/widget'/name) for name in ('UserConfig.java','AppSettings.java')],
        *map(str,(root/'tests/settings').rglob('*.java'))],check=True)
    subprocess.run([str(jdk/'bin/java'), '-cp', out, 'local.monochrome.widget.AppSettingsTest'],check=True)
