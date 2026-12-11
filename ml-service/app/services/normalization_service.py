from datetime import datetime
from typing import Dict, Optional, Tuple


class NormalizationService:
    """
    Converts external provider responses into the unified internal CPCB schema.
    """

    def calculate_sub_indices(
        self,
        pm25,
        pm10,
        no2,
        so2,
        o3,
        co_ug,
    ) -> Dict[str, float]:
        def get_pm25_sub(v):
            if v is None:
                return 0.0
            if v <= 30:
                return v * 50 / 30
            if v <= 60:
                return 50 + (v - 30) * 50 / 30
            if v <= 90:
                return 100 + (v - 60) * 100 / 30
            if v <= 120:
                return 200 + (v - 90) * 100 / 30
            if v <= 250:
                return 300 + (v - 120) * 100 / 130
            return min(500.0, 400 + (v - 250) * 100 / 100)

        def get_pm10_sub(v):
            if v is None:
                return 0.0
            if v <= 100:
                return float(v)
            if v <= 250:
                return 100 + (v - 100) * 100 / 150
            if v <= 350:
                return 200 + (v - 250) * 100 / 100
            if v <= 430:
                return 300 + (v - 350) * 100 / 80
            return min(500.0, 400 + (v - 430) * 100 / 70)

        def get_no2_sub(v):
            if v is None:
                return 0.0
            if v <= 40:
                return v * 50 / 40
            if v <= 80:
                return 50 + (v - 40) * 50 / 40
            if v <= 180:
                return 100 + (v - 80) * 100 / 100
            if v <= 280:
                return 200 + (v - 180) * 100 / 100
            if v <= 400:
                return 300 + (v - 280) * 100 / 120
            return min(500.0, 400 + (v - 400) * 100 / 100)

        def get_so2_sub(v):
            if v is None:
                return 0.0
            if v <= 40:
                return v * 50 / 40
            if v <= 80:
                return 50 + (v - 40) * 50 / 40
            if v <= 380:
                return 100 + (v - 80) * 100 / 300
            if v <= 800:
                return 200 + (v - 380) * 100 / 420
            if v <= 1600:
                return 300 + (v - 800) * 100 / 800
            return min(500.0, 400 + (v - 1600) * 100 / 100)

        def get_o3_sub(v):
            if v is None:
                return 0.0
            if v <= 100:
                return float(v)
            if v <= 168:
                return 100 + (v - 100) * 100 / 68
            if v <= 208:
                return 200 + (v - 168) * 100 / 40
            if v <= 748:
                return 300 + (v - 208) * 100 / 540
            return min(500.0, 400 + (v - 748) * 100 / 100)

        def get_co_sub(v_ug):
            if v_ug is None:
                return 0.0
            v = v_ug / 1000.0  # Convert ug/m3 to mg/m3
            if v <= 1.0:
                return v * 50
            if v <= 2.0:
                return 50 + (v - 1.0) * 50
            if v <= 10.0:
                return 100 + (v - 2.0) * 100 / 8
            if v <= 17.0:
                return 200 + (v - 10.0) * 100 / 7
            if v <= 34.0:
                return 300 + (v - 17.0) * 100 / 17
            return min(500.0, 400 + (v - 34) * 100 / 100)

        return {
            "pm25": get_pm25_sub(pm25),
            "pm10": get_pm10_sub(pm10),
            "no2": get_no2_sub(no2),
            "so2": get_so2_sub(so2),
            "o3": get_o3_sub(o3),
            "co": get_co_sub(co_ug),
        }

    def calculate_cpcb_aqi_and_dominant(
        self, pm25, pm10, no2, so2, o3, co_ug
    ) -> Tuple[int, str]:
        subs = self.calculate_sub_indices(pm25, pm10, no2, so2, o3, co_ug)
        positive = {k: v for k, v in subs.items() if v is not None and v > 0}
        if not positive:
            return 0, "pm25"
        dominant = max(positive, key=positive.get)
        return int(round(positive[dominant])), dominant

    def calculate_cpcb_aqi(self, pm25, pm10, no2, so2, o3, co_ug) -> int:
        aqi, _ = self.calculate_cpcb_aqi_and_dominant(pm25, pm10, no2, so2, o3, co_ug)
        return aqi

    def get_category(self, aqi: float) -> str:
        if aqi <= 50:
            return "Good"
        elif aqi <= 100:
            return "Satisfactory"
        elif aqi <= 200:
            return "Moderate"
        elif aqi <= 300:
            return "Poor"
        elif aqi <= 400:
            return "Very Poor"
        else:
            return "Severe"

    def normalize_openweather_item(
        self,
        station: str,
        latitude: float,
        longitude: float,
        item: dict,
        weather: Optional[dict] = None,
    ) -> dict:
        components = item["components"]
        pm25 = components.get("pm2_5")
        pm10 = components.get("pm10")
        co = components.get("co")
        no2 = components.get("no2")
        so2 = components.get("so2")
        o3 = components.get("o3")

        aqi, dominant = self.calculate_cpcb_aqi_and_dominant(
            pm25, pm10, no2, so2, o3, co
        )
        dt = datetime.fromtimestamp(item["dt"])
        cat = self.get_category(aqi)

        doc = {
            "station": station,
            "latitude": latitude,
            "longitude": longitude,
            "timestamp": dt,
            "provider": "OpenWeather",
            "AQI": aqi,
            "category": cat,
            "dominant_pollutant": dominant,
            "pm25": pm25,
            "pm10": pm10,
            "co": co,
            "no2": no2,
            "so2": so2,
            "o3": o3,
            # Historical CPCB schema alignment
            "location_name": station,
            "datetimeLocal": dt,
            "AQI_category": cat,
        }
        if weather:
            doc["weather"] = weather
        return doc

    def normalize_openweather(
        self,
        station: str,
        latitude: float,
        longitude: float,
        response: dict,
        weather: Optional[dict] = None,
    ):
        latest = response["list"][0]
        return self.normalize_openweather_item(
            station=station,
            latitude=latitude,
            longitude=longitude,
            item=latest,
            weather=weather,
        )


normalization_service = NormalizationService()
