from app.core.cities import STATION_COORDINATES
from app.core.station_mapper import normalize_station
from app.repositories.sensor_repository import sensor_repository
from app.services.evaluation_service import evaluation_service
from app.services.feature_engineering_service import feature_engineering_service
from app.services.forecast_service import forecast_service
from app.services.prediction_service import prediction_service
from app.services.shap_service import shap_service


class PredictionPipelineService:
    def predict_station(
        self,
        station: str,
        save: bool = True,
    ):
        city = normalize_station(station)
        readings = sensor_repository.get_recent_readings(station, limit=48)
        features = feature_engineering_service.build_features_from_readings(
            station, readings, idx=0
        )
        forecast = forecast_service.predict(features)

        meta = STATION_COORDINATES.get(station) or STATION_COORDINATES.get(city) or {}
        forecast_24h = forecast_service.forecast_24h(
            station=station,
            readings=readings,
            lat=meta.get("latitude"),
            lon=meta.get("longitude"),
        )

        prediction = None
        explanation = None

        if save:
            prediction = prediction_service.save_prediction(
                station,
                city,
                forecast,
                features,
            )
            try:
                explanation = shap_service.generate_station(
                    station,
                    features,
                    forecast,
                )
            except Exception as e:
                print(f"SHAP generation warning for {station}: {e}")
                explanation = None

            # Ensure walk-forward hourly evaluations are up-to-date
            self.generate_history(station, readings=readings)

        return {
            "features": features,
            "forecast": forecast,
            "forecast_24h": forecast_24h,
            "prediction": prediction,
            "explanation": explanation,
        }

    def generate_history(self, station: str, readings: list | None = None):
        city = normalize_station(station)
        if readings is None:
            readings = sensor_repository.get_recent_readings(station, limit=48)

        # True walk-forward 1-step-ahead historical validation:
        # predict readings[k-1] using features anchored at readings[k] (1h prior)
        max_k = min(len(readings) - 1, 24)
        for k in range(1, max_k + 1):
            target_reading = readings[k - 1]
            features = feature_engineering_service.build_features_from_readings(
                station, readings, idx=k
            )
            forecast = forecast_service.predict(features)
            evaluation_service.save_history(
                station,
                city,
                target_reading,
                forecast,
            )


prediction_pipeline_service = PredictionPipelineService()
