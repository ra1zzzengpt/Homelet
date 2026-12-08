#!/usr/bin/env python3
import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'config/hypr/material'))
import widget_layout as layout

class LayoutTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        old=layout.STATE;self.addCleanup(setattr,layout,'STATE',old)
        layout.STATE=Path(self.temp.name)/'widgets.json'
    def test_roundtrip_retains_other_monitors(self):
        layout.save_monitor('DP-1',[{'kind':'clock','x':.5,'y':.4,'w':.2,'h':.3}])
        first=layout.load()['DP-1']
        layout.save_monitor('eDP-1',[{'kind':'weather'}])
        self.assertEqual(layout.load()['DP-1'],first)
        self.assertEqual(layout.load()['eDP-1'][0]['kind'],'weather')
        self.assertEqual(layout.STATE.stat().st_mode & 0o777,0o600)
    def test_bad_layouts_do_not_crash(self):
        layout.STATE.write_text('{broken');self.assertEqual(layout.load(),{})
        self.assertIsNone(layout.normalize({'kind':'clock','x':float('nan')}))
        self.assertIsNone(layout.normalize({'kind':'arbitrary command'}))
        self.assertIsNone(layout.normalize(None))
    def test_geometry_remains_on_screen(self):
        item=layout.normalize({'kind':'visualizer','x':2,'y':-1,'w':3,'h':-1})
        self.assertGreater(item['w'],0);self.assertGreater(item['h'],0)
        self.assertGreaterEqual(item['y'],0)
        self.assertLessEqual(item['x']+item['w'],1)
        self.assertLessEqual(item['y']+item['h'],1)
    def test_fixed_aspect_and_scale_for_every_kind(self):
        for screen in [(1920,1280),(800,600),(320,240)]:
            for kind,(_,bw,bh) in layout.SPECS.items():
                item=layout.normalize({'kind':kind,'x':.8,'y':.8,'w':.9,'h':.02})
                fitted=layout.fit(item,screen)
                for dx,dy in [(300,-100),(-10000,-1),(10000,10000)]:
                    result=layout.resize(fitted,screen,dx,dy)
                    w,h=result['w']*screen[0],result['h']*screen[1]
                    self.assertAlmostEqual(w/h,bw/bh)
                    self.assertLessEqual(w/bw,layout.MAX_SCALE+1e-9)
                    self.assertLessEqual(result['x']+result['w'],1.000001)
                    self.assertLessEqual(result['y']+result['h'],1.000001)

    def test_rotation_is_normalized_and_persisted(self):
        self.assertEqual(layout.normalize({'kind':'clock'})['rotation'],0)
        self.assertAlmostEqual(layout.normalize({'kind':'cookie6','rotation':405})['rotation'],45)
        self.assertAlmostEqual(layout.normalize({'kind':'cookie6','rotation':-30})['rotation'],330)
        self.assertIsNone(layout.normalize({'kind':'cookie6','rotation':float('inf')}))
        fitted=layout.fit(layout.normalize({'kind':'cookie6','rotation':30}),(1920,1280))
        self.assertAlmostEqual(fitted['rotation'],30)
        layout.save_monitor('DP-1',[{'kind':'cookie6','rotation':-30}])
        self.assertAlmostEqual(layout.load()['DP-1'][0]['rotation'],330)

    def test_material_shapes_are_registered(self):
        for kind in ('cookie4','cookie6','cookie7','cookie9','cookie12','puffy','sunny'):
            self.assertIn(kind,layout.SPECS)

    def test_removal_is_persistent_and_bounded(self):
        layout.save_monitor('DP-1',[{'kind':'clock'}]*40)
        self.assertEqual(len(layout.load()['DP-1']),32)
        layout.save_monitor('DP-1',[]);self.assertEqual(layout.load()['DP-1'],[])

if __name__=='__main__':unittest.main()
