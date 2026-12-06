#!/usr/bin/env python3
"""Weather API contract: panel compatibility and optional forecast data."""
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'config/waybar'))
import weather

class WeatherTest(unittest.TestCase):
    def fetch(self, details=False, daily=None):
        data={'current':{'temperature_2m':-3,'apparent_temperature':-6,
              'wind_speed_10m':2,'weather_code':71,'is_day':0,'time':'2026-12-07T01:00'},
              'timezone':'Europe/Moscow','daily':daily or {}}
        with patch.object(Path,'read_text',return_value=json.dumps({'city':'A & B','latitude':55,'longitude':37})), patch.object(weather,'urlopen',return_value=io.StringIO(json.dumps(data))):
            return weather.weather(details=details)

    def test_panel_contract(self):
        result=self.fetch()
        self.assertEqual(set(result),{'text','tooltip'})
        self.assertEqual(result['text'],'-3°C')
        self.assertIn('A &amp; B',result['tooltip'])

    def test_desktop_details_and_missing_daily(self):
        data=self.fetch(True)
        self.assertFalse(data['day'])
        self.assertEqual(data['code'],71)
        self.assertIsNone(data['high'])
        data=self.fetch(True,{'temperature_2m_max':[-1],'temperature_2m_min':[None]})
        self.assertEqual(data['high'],-1)
        self.assertIsNone(data['low'])

if __name__=='__main__':unittest.main()
