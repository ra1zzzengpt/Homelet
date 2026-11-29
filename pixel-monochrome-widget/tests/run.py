#!/usr/bin/env python3
"""Run the calendar parser tests without Android or network access."""
import importlib.util
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('builder', root/'build.py')
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
jdk = builder.java_home()
with tempfile.TemporaryDirectory(prefix='monochrome-tests-') as out:
    subprocess.run([str(jdk/'bin/javac'), '--release', '8', '-encoding', 'UTF-8', '-d', out,
        str(root/'app/src/main/java/local/monochrome/widget/Contributions.java'),
        str(root/'tests/ContributionsTest.java')], check=True)
    subprocess.run([str(jdk/'bin/java'), '-cp', out, 'local.monochrome.widget.ContributionsTest'], check=True)
