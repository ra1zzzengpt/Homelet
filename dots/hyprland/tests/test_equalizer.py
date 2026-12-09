#!/usr/bin/env python3
"""The Waybar equalizer stays a pure text renderer outside CAVA."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'config/waybar'))
import equalizer


class EqualizerTest(unittest.TestCase):
    def test_frame_values_render_as_compact_bars(self):
        values = equalizer.parse_frame(b'0;100;50;25;75;10;90;\n')
        self.assertEqual(values, [0, 100, 50, 25, 75, 10, 90])
        self.assertEqual(equalizer.render(values), '▁█▅▃▇▁█')
        self.assertEqual(equalizer.render([0] * 7), equalizer.SILENT)
        self.assertEqual(len(equalizer.render([100])), equalizer.BARS)

    def test_broken_frames_are_ignored(self):
        self.assertIsNone(equalizer.parse_frame(b'not ascii'))
        self.assertIsNone(equalizer.parse_frame(b'1;2;3\n'))
        self.assertIsNone(equalizer.parse_frame(b'one;two\n'))

    def test_config_reads_the_default_sink_and_has_seven_bars(self):
        text = equalizer.config_text('auto')
        self.assertIn('source = auto', text)
        self.assertIn(f'bars = {equalizer.BARS}', text)
        self.assertIn('data_format = ascii', text)


if __name__ == '__main__':
    unittest.main()
