#!/usr/bin/env python3
"""One bounded request per Waybar interval; output Waybar JSON even offline."""
import html
import json
import math
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen


def weather(details=False):
    location = json.loads(Path(__file__).with_name("weather.json").read_text())
    latitude, longitude = float(location["latitude"]), float(location["longitude"])
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        raise ValueError("Invalid coordinates")
    params = urlencode({
        "latitude": latitude, "longitude": longitude,
        "current": "temperature_2m,apparent_temperature,wind_speed_10m,weather_code,is_day",
        "daily": "temperature_2m_max,temperature_2m_min", "forecast_days": 1,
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
    if details:
        daily = data.get("daily", {})
        def daily_value(key):
            values = daily.get(key) or []
            value = values[0] if values else None
            return value if isinstance(value, (int, float)) and math.isfinite(value) else None
        return {"temperature": temperature, "city": str(location["city"]),
                "code": current.get("weather_code"), "day": current.get("is_day", 1) == 1,
                "high": daily_value("temperature_2m_max"),
                "low": daily_value("temperature_2m_min")}
    return {"text": f"{temperature:+.0f}°C", "tooltip": html.escape(tooltip)}


if __name__ == "__main__":
    try:
        result = weather()
    except (OSError, ValueError, KeyError, TypeError):
        result = {"text": "--°C", "tooltip": "Weather unavailable. Check your connection and waybar/weather.json"}
    print(json.dumps(result, ensure_ascii=False))
