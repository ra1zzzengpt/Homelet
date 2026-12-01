#!/usr/bin/env python3
"""One bounded request per Waybar interval; output Waybar JSON even offline."""
import html
import json
import math
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen


def weather():
    location = json.loads(Path(__file__).with_name("weather.json").read_text())
    latitude, longitude = float(location["latitude"]), float(location["longitude"])
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        raise ValueError("Invalid coordinates")
    params = urlencode({
        "latitude": latitude, "longitude": longitude,
        "current": "temperature_2m,apparent_temperature,wind_speed_10m",
        "wind_speed_unit": "ms", "timezone": "auto",
    })
    with urlopen("https://api.open-meteo.com/v1/forecast?" + params, timeout=10) as response:
        data = json.load(response)
    current = data["current"]
    temperature = float(current["temperature_2m"])
    apparent = float(current["apparent_temperature"])
    wind = float(current["wind_speed_10m"])
    if not all(math.isfinite(value) for value in (temperature, apparent, wind)):
        raise ValueError("Invalid weather data")
    tooltip = (f'{location["city"]}: {temperature:+.1f} °C\n'
               f'Feels like: {apparent:+.1f} °C · Wind: {wind:.1f} m/s\n'
               f'{current["time"]} ({data["timezone"]})\nOpen-Meteo')
    return {"text": f"{temperature:+.0f}°C", "tooltip": html.escape(tooltip)}


if __name__ == "__main__":
    try:
        result = weather()
    except (OSError, ValueError, KeyError, TypeError):
        result = {"text": "--°C", "tooltip": "Weather unavailable. Check your connection and waybar/weather.json"}
    print(json.dumps(result, ensure_ascii=False))
