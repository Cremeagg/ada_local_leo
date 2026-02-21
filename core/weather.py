import os
import requests
from datetime import datetime
from core.settings_store import settings

ADA_DEBUG = os.getenv("ADA_DEBUG", "0") == "1"

def dlog(msg: str):
    if ADA_DEBUG:
        print(f"[Weather][DEBUG] {msg}")

ALLOWED_UNITS = {"celsius": "°C", "fahrenheit": "°F"}

class WeatherManager:
    """Manages weather data fetching from Open-Meteo API."""

    def __init__(self):
        self.base_url = "https://api.open-meteo.com/v1/forecast"
        self.current_weather = None
        self.last_fetch = None
        dlog("WeatherManager initialised")

    def _read_weather_settings(self):
        # Read from settings (and allow backward-compat keys)
        lat = settings.get("weather.latitude", -34.9285)
        lon = settings.get("weather.longitude", 138.6007)
        city = settings.get("weather.city", "Adelaide, SA")

        unit = settings.get("weather.unit", None)
        if unit is None:
            # Backwards compat: weather.use_fahrenheit (if you ever add it)
            use_f = settings.get("weather.use_fahrenheit", None)
            if isinstance(use_f, bool):
                unit = "fahrenheit" if use_f else "celsius"

        unit = (str(unit).strip().lower() if unit else "celsius")
        if unit in ("c", "celcius", "celsius"): unit = "celsius"
        if unit in ("f", "fahrenheit"): unit = "fahrenheit"

        # Assertions (fail fast, loud)
        assert isinstance(lat, (int, float)), f"weather.latitude must be number, got {type(lat)}"
        assert isinstance(lon, (int, float)), f"weather.longitude must be number, got {type(lon)}"
        assert -90 <= float(lat) <= 90, f"weather.latitude out of range: {lat}"
        assert -180 <= float(lon) <= 180, f"weather.longitude out of range: {lon}"
        assert unit in ALLOWED_UNITS, f"weather.unit must be one of {list(ALLOWED_UNITS)}, got: {unit}"

        dlog(f"Settings read -> city={city!r}, lat={lat}, lon={lon}, unit={unit}")
        return float(lat), float(lon), str(city), unit, ALLOWED_UNITS[unit]

    def get_weather(self):
        """Fetches current and hourly weather. Returns dict."""
        try:
            lat, lon, city, unit, unit_symbol = self._read_weather_settings()

            params = {
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_2m,weather_code,is_day",
                "hourly": "temperature_2m,weather_code",
                "temperature_unit": unit,
                "timezone": "auto",
                "forecast_days": 1
            }

            dlog(f"Requesting Open-Meteo -> {self.base_url} params={params}")
            response = requests.get(self.base_url, params=params, timeout=10)
            dlog(f"HTTP status={response.status_code}")
            response.raise_for_status()

            data = response.json()
            assert isinstance(data, dict), "Open-Meteo response must be a JSON object"

            current = data.get("current", {})
            assert isinstance(current, dict), "Open-Meteo 'current' must be dict"
            temp = current.get("temperature_2m", None)
            code = current.get("weather_code", None)

            dlog(f"Current payload -> temperature_2m={temp}, weather_code={code}, keys={list(current.keys())}")

            assert temp is not None, "Missing current.temperature_2m in Open-Meteo response"
            assert code is not None, "Missing current.weather_code in Open-Meteo response"

            self.current_weather = {
                "city": city,
                "unit": unit,
                "unit_symbol": unit_symbol,
                "temp": float(temp),
                "code": int(code),
                "is_day": int(current.get("is_day", 1)),
            }

            hourly = data.get("hourly", {})
            times = hourly.get("time", [])
            temps = hourly.get("temperature_2m", [])
            codes = hourly.get("weather_code", [])

            dlog(f"Hourly lengths -> time={len(times)} temps={len(temps)} codes={len(codes)}")

            now_hour = datetime.now().hour
            forecast_step = []
            for i in range(now_hour, min(now_hour + 7, len(times)), 2):
                t_str = datetime.fromisoformat(times[i]).strftime("%I%p").lstrip("0")
                forecast_step.append({ "time": t_str, "temp": temps[i], "code": codes[i] })

            self.current_weather["forecast"] = forecast_step[:4]
            self.current_weather["high"] = max(temps) if temps else self.current_weather["temp"]
            self.current_weather["low"]  = min(temps) if temps else self.current_weather["temp"]

            self.last_fetch = datetime.now()
            dlog(f"Weather computed -> {self.current_weather}")

            return self.current_weather

        except Exception as e:
            print(f"[Weather][ERROR] {e}")
            return None

weather_manager = WeatherManager()
