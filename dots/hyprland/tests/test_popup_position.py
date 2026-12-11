"""Popup placement without opening windows or moving the user's pointer."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'config/waybar'))
import popup_position as p


class PositionTest(unittest.TestCase):
    def test_center_and_edges(self):
        self.assertEqual(p.left_margin(600,400,1920),400)
        self.assertEqual(p.left_margin(10,400,1920),8)
        self.assertEqual(p.left_margin(1910,400,1920),1512)
        self.assertEqual(p.left_margin(100,400,300),8)

    def test_scaled_monitor_with_negative_origin(self):
        monitors=[dict(name='DP-1',x=-1920,y=0,width=3840,height=2160,scale=2)]
        with patch.object(p.subprocess,'check_output',side_effect=[json.dumps({'x':-1000,'y':20}),json.dumps(monitors)]):
            origin=p.capture()
        self.assertEqual(origin['name'],'DP-1')
        self.assertEqual(origin['width'],1920)
        self.assertEqual(origin['x'],920)

    def test_rotated_monitor(self):
        monitors=[dict(name='DP-2',x=0,y=0,width=1920,height=1080,scale=1,transform=1)]
        with patch.object(p.subprocess,'check_output',side_effect=[json.dumps({'x':1000,'y':1500}),json.dumps(monitors)]):
            self.assertEqual(p.capture()['width'],1080)

    def test_unavailable_compositor(self):
        with patch.object(p.subprocess,'check_output',side_effect=subprocess.TimeoutExpired('hyprctl',1)):
            self.assertIsNone(p.capture())
        self.assertIn('--anchor=top',p.fuzzel_args(None))

    def test_connection_menus_use_clicked_output(self):
        args=p.fuzzel_args({'name':'DP-1','x':1900,'width':1920})
        self.assertIn('--output=DP-1',args)
        self.assertIn('--x-margin=1452',args)


if __name__=='__main__':unittest.main()
