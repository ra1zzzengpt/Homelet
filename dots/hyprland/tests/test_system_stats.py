#!/usr/bin/env python3
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'config/waybar'))
from system_stats import cpu_snapshot,cpu_usage,memory_info
import palettes
from gi.repository import Gtk

class MetricsTest(unittest.TestCase):
    def test_cpu_excludes_duplicate_guest_time(self):
        before=cpu_snapshot('cpu 100 0 50 850 0 0 0 0 40 0\n')
        after=cpu_snapshot('cpu 130 0 60 910 0 0 0 0 60 0\n')
        self.assertAlmostEqual(cpu_usage(before,after)['cpu'],40)
    def test_cpu_reset_and_hotplug(self):
        self.assertEqual(cpu_usage({'cpu':(100,50)}, {'cpu':(20,10),'cpu1':(30,20)}),{'cpu':0,'cpu1':0})
    def test_memory_counts_reclaimable_cache_as_available(self):
        self.assertEqual(memory_info('MemTotal: 1000 kB\nMemFree: 50 kB\nMemAvailable: 400 kB\nSwapTotal: 200 kB\nSwapFree: 150 kB'),(1024000,614400,204800,51200))
    def test_palette_css_parses(self):
        base=(Path(__file__).resolve().parents[1]/'config/waybar/popups.css').read_text()
        for name in palettes.PALETTES:
            provider=Gtk.CssProvider();provider.load_from_data((base+'\n'+palettes.css(name)).encode())

if __name__=='__main__':unittest.main()
