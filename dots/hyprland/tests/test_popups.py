#!/usr/bin/env python3
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'config/waybar'))
import popups

WAYBAR=Path(__file__).resolve().parents[1]/'config/waybar'

class BrightnessTest(unittest.TestCase):
    def test_reads_first_backlight_device_and_percent(self):
        with patch.object(popups,'command',return_value='intel_backlight,backlight,456,100%,456\n'):
            self.assertEqual(popups.backlight(),('intel_backlight',100))
        with patch.object(popups,'command',return_value='intel_backlight,backlight,91,20%,456\n'):
            self.assertEqual(popups.backlight(),('intel_backlight',20))

    def test_rejects_missing_or_malformed_output(self):
        for output in ['','\n','intel_backlight,backlight\n']:
            with patch.object(popups,'command',return_value=output):
                with self.assertRaises(ValueError):popups.backlight()

    def test_percent_is_clamped_above_zero(self):
        with patch.object(popups,'command',return_value='intel_backlight,backlight,0,0%,456\n'):
            self.assertEqual(popups.backlight()[1],1)

    def test_brightness_is_a_command_line_mode(self):
        source=(WAYBAR/'popups.py').read_text()
        self.assertIn('"brightness": "Brightness"',source)
        self.assertIn('"volume", "brightness", "power"',source)

    def test_backlight_module_opens_the_popup(self):
        config=(WAYBAR/'config.jsonc').read_text()
        self.assertIn('popups.py\\" brightness',config)

if __name__=='__main__':unittest.main()
