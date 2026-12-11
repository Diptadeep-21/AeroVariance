from app.core.cities import STATION_COORDINATES
from app.core.logger import logger
from app.core.station_mapper import normalize_station
from app.repositories.prediction_repository import prediction_repository
from app.repositories.sensor_repository import sensor_repository
from app.services.advisory_service import advisory_service
from app.services.attribution_service import attribution_service
from app.services.prediction_pipeline_service import prediction_pipeline_service
from app.services.sync_service import sync_service


class StationDashboardService:
    def get_dashboard(self, station: str):
        city = normalize_station(station)

        # Ensure live reading + weather + 48h continuous history
        try:
            coords = STATION_COORDINATES.get(station) or STATION_COORDINATES.get(city)
            if coords:
                sync_service.sync_station(
                    station=station,
                    latitude=coords["latitude"],
                    longitude=coords["longitude"],
                )
        except Exception as sync_err:
            logger.warning(f"Station live sync notice for {station}: {sync_err}")

        latest = sensor_repository.latest(station)
        forecast_24h = []

        try:
            pipeline = prediction_pipeline_service.predict_station(
                station,
                save=True,
            )
            forecast = pipeline["prediction"]
            forecast_24h = pipeline.get("forecast_24h", [])
            latest_prediction = (
                pipeline["explanation"]
                if pipeline["explanation"] is not None
                else pipeline["prediction"]
            )
        except Exception as e:
            logger.warning(f"Prediction pipeline fallback for {station}: {e}")
            forecast = prediction_repository.latest(station)
            latest_prediction = attribution_service.get_latest_for_station(station)

        advisory = None
        if forecast and forecast.get("category"):
            advisory = advisory_service.get_advisory(forecast["category"])
        elif latest and latest.get("category"):
            advisory = advisory_service.get_advisory(latest["category"])

        return {
            "station": station,
            "latest_reading": latest,
            "forecast": forecast,
            "forecast_24h": forecast_24h,
            "latest_prediction": latest_prediction,
            "advisory": advisory,
        }


station_dashboard_service = StationDashboardService()
