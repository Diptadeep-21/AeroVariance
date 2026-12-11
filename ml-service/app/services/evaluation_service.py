from datetime import datetime

from app.core.station_mapper import normalize_station
from app.repositories.evaluation_repository import evaluation_repository
from app.repositories.prediction_repository import prediction_repository
from app.repositories.sensor_repository import sensor_repository
from app.utils.mongo import serialize


class EvaluationService:
    def evaluate_station(self, station: str):
        pred = prediction_repository.latest(station)
        actual = sensor_repository.get_latest_reading(station)

        if pred is None or actual is None:
            return None

        observed = actual.get("AQI")
        if observed is None:
            observed = actual.get("aqi")
        if observed is None:
            return None

        predicted = float(pred["predicted_aqi"])
        observed = float(observed)
        actual_ts = (
            actual.get("timestamp")
            or actual.get("datetimeLocal")
            or datetime.utcnow()
        )

        existing = evaluation_repository.exists(station, actual_ts)
        if existing:
            return serialize(existing)

        doc = {
            "station": station,
            "timestamp": actual_ts,
            "predicted_aqi": round(predicted, 2),
            "actual_aqi": round(observed, 2),
            "absolute_error": round(abs(predicted - observed), 2),
        }
        evaluation_repository.save(doc)
        return serialize(doc)

    def save_history(
        self,
        station: str,
        city: str,
        reading: dict,
        forecast: dict,
    ):
        ts = (
            reading.get("timestamp")
            or reading.get("datetimeLocal")
            or reading.get("datetimeUtc")
        )
        if ts is None:
            return

        if evaluation_repository.exists(station, ts):
            return

        actual = reading.get("AQI")
        if actual is None:
            actual = reading.get("aqi")
        if actual is None:
            return

        actual_f = float(actual)
        pred_f = float(forecast["predicted_aqi"])

        doc = {
            "station": station,
            "timestamp": ts,
            "predicted_aqi": round(pred_f, 2),
            "actual_aqi": round(actual_f, 2),
            "absolute_error": round(abs(pred_f - actual_f), 2),
        }
        evaluation_repository.save(doc)


evaluation_service = EvaluationService()
