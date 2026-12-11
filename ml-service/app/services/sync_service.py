from datetime import datetime, timedelta
from pathlib import Path

from app.clients.openweather_client import openweather_client
from app.core.logger import logger
from app.repositories.sensor_repository import sensor_repository
from app.services.normalization_service import normalization_service

DATASET_FALLBACK = (
    Path(__file__).resolve().parents[3] / "datasets" / "processed" / "aqi_hourly_clean.csv"
)


class SyncService:
    FRESHNESS_WINDOW = timedelta(minutes=10)

    def _backfill_history(
        self,
        station: str,
        latitude: float,
        longitude: float,
        hours: int = 48,
    ) -> int:
        try:
            hist_resp = openweather_client.get_air_quality_history(
                latitude, longitude, hours=hours
            )
            items = hist_resp.get("list", [])
            inserted = 0
            for item in items:
                doc = normalization_service.normalize_openweather_item(
                    station=station,
                    latitude=latitude,
                    longitude=longitude,
                    item=item,
                )
                sensor_repository.upsert_reading(doc)
                inserted += 1
            return inserted
        except Exception as e:
            logger.warning(f"History backfill skipped for {station}: {e}")
            return 0

    def _seed_offline_fallback(self, station: str, latitude: float, longitude: float) -> int:
        """If OpenWeather is unreachable and DB is empty, seed 24h from clean CPCB dataset."""
        if not DATASET_FALLBACK.exists():
            return 0
        try:
            import pandas as pd

            df = pd.read_csv(DATASET_FALLBACK)
            sub = df[df["location_name"] == station]
            if sub.empty:
                sub = df.tail(24)
            else:
                sub = sub.tail(24)

            now = datetime.now().replace(minute=0, second=0, microsecond=0)
            rows = sub.to_dict("records")
            for idx, r in enumerate(rows):
                dt = now - timedelta(hours=len(rows) - 1 - idx)
                aqi = float(r.get("AQI", 65))
                cat = normalization_service.get_category(aqi)
                doc = {
                    "station": station,
                    "location_name": station,
                    "latitude": latitude,
                    "longitude": longitude,
                    "timestamp": dt,
                    "datetimeLocal": dt,
                    "provider": "CPCB-Offline-Fallback",
                    "AQI": round(aqi, 1),
                    "category": cat,
                    "AQI_category": cat,
                    "dominant_pollutant": r.get("dominant_pollutant", "pm25"),
                    "pm25": float(r.get("pm25", 25.0)),
                    "pm10": float(r.get("pm10", 55.0)),
                    "co": float(r.get("co", 450.0)),
                    "no2": float(r.get("no2", 22.0)),
                    "so2": float(r.get("so2", 8.0)),
                    "o3": float(r.get("o3", 30.0)),
                }
                sensor_repository.upsert_reading(doc)
            return len(rows)
        except Exception as e:
            logger.warning(f"Offline fallback seeding failed for {station}: {e}")
            return 0

    def sync_station(
        self,
        station: str,
        latitude: float,
        longitude: float,
        force: bool = False,
        run_pipeline: bool = False,
    ):
        recent = sensor_repository.get_recent_readings(station, limit=24)
        if not force and len(recent) >= 24:
            latest_dt = sensor_repository._parse_dt(recent[0])
            if (
                latest_dt != datetime.min
                and (datetime.now() - latest_dt) < self.FRESHNESS_WINDOW
                and recent[0].get("weather")
            ):
                return {
                    "station": station,
                    "status": "cached",
                    "reading": recent[0],
                }

        # Ensure continuous 48h history exists for accurate lags & rolling features
        if len(recent) < 24:
            self._backfill_history(station, latitude, longitude, hours=48)

        try:
            response = openweather_client.get_air_quality(latitude, longitude)
            weather = None
            try:
                weather = openweather_client.get_weather(latitude, longitude)
            except Exception as w_err:
                logger.debug(f"Weather fetch failed for {station}: {w_err}")

            document = normalization_service.normalize_openweather(
                station=station,
                latitude=latitude,
                longitude=longitude,
                response=response,
                weather=weather,
            )
            sensor_repository.upsert_reading(document)
        except Exception as e:
            logger.warning(f"OpenWeather live sync failed for {station}: {e}")
            if not recent:
                self._seed_offline_fallback(station, latitude, longitude)
            latest_fallback = sensor_repository.get_latest_reading(station)
            return {
                "station": station,
                "status": "fallback",
                "reading": latest_fallback,
            }

        if run_pipeline:
            try:
                from app.services.prediction_pipeline_service import (
                    prediction_pipeline_service,
                )
                prediction_pipeline_service.predict_station(station, save=True)
            except Exception as e:
                logger.warning(f"Prediction pipeline skipped during sync for {station}: {e}")

        return {
            "station": station,
            "status": "success",
            "reading": document,
        }


sync_service = SyncService()
