#!/usr/bin/env python3
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'config/hypr/material'))
import settings_backend as b

class SettingsTest(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        for name,value in [('CONFIG',self.root/'config'),('STATE',self.root/'state')]:
            mock=patch.object(b,name,value);mock.start();self.addCleanup(mock.stop)
        (b.CONFIG/'waybar').mkdir(parents=True)
        source=Path(__file__).resolve().parents[1]/'config/waybar/config.jsonc'
        self.data=json.loads(source.read_text());self.data['custom/ssh']['on-click']='personal command';self.data['personal']='keep me'
        self.target=self.root/'actual-config.json';self.target.write_text(json.dumps(self.data))
        (b.CONFIG/'waybar/config.jsonc').symlink_to(self.target)
        self.restart=patch.object(b.subprocess,'run',return_value=Mock(returncode=0));self.restart.start();self.addCleanup(self.restart.stop)

    def test_module_toggle_preserves_actions_groups_and_symlinks(self):
        before=self.target.read_bytes()
        b.edit_module('modules-right','cpu',False)
        after=b.read_bar();self.assertNotIn('cpu',after['modules-right'])
        self.assertEqual(after['cpu'],self.data['cpu']);self.assertEqual(after['personal'],'keep me')
        self.assertEqual(after['custom/ssh']['on-click'],'personal command')
        self.assertEqual(after['group/date-weather'],self.data['group/date-weather'])
        self.assertTrue((b.CONFIG/'waybar/config.jsonc').is_symlink())
        self.assertEqual(next((b.STATE/'settings-backups').iterdir()).read_bytes(),before)
        b.edit_module('modules-right','cpu',True);self.assertEqual(b.read_bar()['modules-right'].count('cpu'),1)

    def test_nested_toggle_and_reorder(self):
        b.edit_module('group/date-weather','custom/weather',False)
        self.assertNotIn('custom/weather',b.read_bar()['group/date-weather']['modules'])
        b.edit_module('group/date-weather','clock#time',direction=-1)
        self.assertEqual(b.read_bar()['group/date-weather']['modules'][0],'clock#time')
        self.assertEqual(b.read_bar()['modules-center'],self.data['modules-center'])

    def test_reload_failure_rolls_back(self):
        before=self.target.read_bytes()
        with patch.object(b.subprocess,'run',return_value=Mock(returncode=2)):
            with self.assertRaises(RuntimeError):b.edit_module('modules-right','cpu',False)
        self.assertEqual(self.target.read_bytes(),before)

    def test_scale_persists_only_after_success(self):
        with patch.object(b,'monitors',side_effect=[[{'name':'DP-1','scale':1.5}],[{'name':'DP-1','scale':2}]]),patch.object(b,'run',return_value='ok'),patch.object(b.time,'sleep'):
            self.assertEqual(b.set_scale('DP-1',2),1.5)
        self.assertEqual(b.scales(),{'DP-1':2})
        with patch.object(b,'monitors',side_effect=[[{'name':'DP-1','scale':2}],[{'name':'DP-1','scale':2}]]),patch.object(b,'run',return_value='ok') as run,patch.object(b.time,'sleep'):
            with self.assertRaises(ValueError):b.set_scale('DP-1',1.25)
            self.assertIn('2)',run.call_args.args[0][-1])
        self.assertEqual(b.scales(),{'DP-1':2})

    def test_rejects_invalid_scale_and_output(self):
        for name,value in [('DP-1',float('nan')),('DP-1',0),('DP-1',10),('DP-1"; os.execute("x")',1.5)]:
            with self.assertRaises(ValueError):b.set_scale(name,value)
        self.assertFalse((b.STATE/'display-scales.conf').exists())

if __name__=='__main__':unittest.main()
