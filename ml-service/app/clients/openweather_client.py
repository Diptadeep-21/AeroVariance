import time
import requests

from app.core.config import OPENWEATHER_API_KEY, OPENWEATHER_BASE_URL


class OpenWeatherClient:
    AIR_POLLUTION_URL = f"{OPENWEATHER_BASE_URL}/data/2.5/air_pollution"
    WEATHER_URL = f"{OPENWEATHER_BASE_URL}/data/2.5/weather"

    def __init__(self):
        self._session = requests.Session()
        self._forecast_cache: dict = {}

    def get_air_quality(self, latitude: float, longitude: float):
        response = self._session.get(
            self.AIR_POLLUTION_URL,
            params={
                "lat": latitude,
                "lon": longitude,
                "appid": OPENWEATHER_API_KEY,
            },
            timeout=10,
        )
        response.raise_for_status()
        return response.json()

    def get_air_quality_history(
        self,
        latitude: float,
        longitude: float,
        hours: int = 48,
    ):
        end_ts = int(time.time())
        start_ts = end_ts - (hours * 3600)
        response = self._session.get(
            f"{self.AIR_POLLUTION_URL}/history",
            params={
                "lat": latitude,
                "lon": longitude,
                "start": start_ts,
                "end": end_ts,
                "appid": OPENWEATHER_API_KEY,
            },
            timeout=12,
        )
        response.raise_for_status()
        return response.json()

    def get_air_quality_forecast(self, latitude: float, longitude: float):
        key = (round(latitude, 3), round(longitude, 3))
        now = time.time()
        cached = self._forecast_cache.get(key)
        if cached and (now - cached[0]) < 600:
            return cached[1]
        response = self._session.get(
            f"{self.AIR_POLLUTION_URL}/forecast",
            params={
                "lat": latitude,
                "lon": longitude,
                "appid": OPENWEATHER_API_KEY,
            },
            timeout=12,
        )
        response.raise_for_status()
        data = response.json()
        self._forecast_cache[key] = (now, data)
        return data

    def get_weather(self, latitude: float, longitude: float):
        response = self._session.get(
            self.WEATHER_URL,
            params={
                "lat": latitude,
                "lon": longitude,
                "units": "metric",
                "appid": OPENWEATHER_API_KEY,
            },
            timeout=8,
        )
        response.raise_for_status()
        data = response.json()
        main = data.get("main", {})
        wind = data.get("wind", {})
        weather_list = data.get("weather", [{}])
        w0 = weather_list[0] if weather_list else {}
        return {
            "temperature": round(float(main["temp"]), 1) if main.get("temp") is not None else None,
            "feels_like": round(float(main["feels_like"]), 1) if main.get("feels_like") is not None else None,
            "humidity": main.get("humidity"),
            "pressure": main.get("pressure"),
            "wind_speed": round(float(wind.get("speed", 0.0)), 1),
            "wind_deg": wind.get("deg"),
            "visibility_km": round(float(data.get("visibility", 0)) / 1000.0, 1)
            if data.get("visibility") is not None
            else None,
            "condition": w0.get("main"),
            "description": w0.get("description", "").title() if w0.get("description") else None,
        }


openweather_client = OpenWeatherClient()
