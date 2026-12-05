#!/usr/bin/env python3
import importlib.util
from pathlib import Path
import tempfile
import unittest
import sys

MODULE = Path(__file__).resolve().parents[1]/'config/hypr/material/wallpaper_library.py'
spec = importlib.util.spec_from_file_location('wallpaper_library', MODULE)
lib = importlib.util.module_from_spec(spec); spec.loader.exec_module(lib)

class WallpaperTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name); lib.STATE = self.root/'state'

    def test_folders_favorites_and_unicode_roundtrip(self):
        data = {'folders':[str(self.root/'Обои с пробелами')], 'favorites':['/tmp/пример.jpg'], 'selected':'/tmp/пример.jpg'}
        lib.save_settings(data)
        self.assertEqual(lib.read_settings(),data)
        self.assertEqual(list(lib.STATE.glob('.settings-*')),[])

    def test_discovery_deduplicates_and_ignores_missing_folders(self):
        (self.root/'photo.jpg').write_bytes(b'fake')
        (self.root/'note.txt').write_text('ignored')
        data = {'folders':[str(self.root),str(self.root),str(self.root/'missing')]}
        paths = lib.discover(data)
        self.assertEqual(paths.count(self.root/'photo.jpg'),1)
        self.assertNotIn(self.root/'note.txt',paths)

    def test_apply_copies_image_and_keeps_it_after_source_removed(self):
        import shutil
        source = self.root/'source with spaces.png'; shutil.copyfile(lib.DEFAULT,source)
        lib.apply_image(source)
        self.assertEqual(lib.read_settings()['selected'],str(source))
        source.unlink()
        self.assertTrue((lib.STATE/'current.png').read_bytes().startswith(b'\x89PNG'))

    def test_invalid_image_preserves_previous_selection(self):
        lib.apply_image(lib.DEFAULT)
        before = (lib.STATE/'current.png').read_bytes()
        prefs = lib.read_settings()
        bad = self.root/'bad.png'; bad.write_text('not an image')
        with self.assertRaises((ValueError,TypeError)):
            lib.apply_image(bad)
        self.assertEqual(before,(lib.STATE/'current.png').read_bytes())
        self.assertEqual(prefs,lib.read_settings())

if __name__ == '__main__': unittest.main()
