import math
from datetime import datetime, timedelta
from statistics import mean

from app.repositories.sensor_repository import sensor_repository


POLLUTANTS = ["AQI", "pm25", "pm10", "no2", "o3", "co", "so2"]


class FeatureEngineeringService:
    def build_features_from_readings(
        self,
        station: str,
        readings: list,
        idx: int = 0,
    ) -> dict:
        if not readings:
            raise ValueError(f"No readings found for '{station}'.")
        if idx >= len(readings):
            raise ValueError("History index out of range.")

        anchor = readings[idx]
        ts = (
            anchor.get("timestamp")
            or anchor.get("datetimeLocal")
            or anchor.get("datetimeUtc")
        )
        if ts is None:
            raise ValueError("Reading has no timestamp.")
        if isinstance(ts, str):
            ts = datetime.fromisoformat(ts.replace("Z", ""))

        # Target timestamp is t + 1h when predicting next step from anchor t
        target_ts = ts + timedelta(hours=1) if idx == 0 else (
            readings[idx - 1].get("timestamp")
            or readings[idx - 1].get("datetimeLocal")
            or ts + timedelta(hours=1)
        )
        if isinstance(target_ts, str):
            target_ts = datetime.fromisoformat(target_ts.replace("Z", ""))

        hour = target_ts.hour
        dow = target_ts.weekday()
        month = target_ts.month

        def val_at(offset_from_idx: int, field: str):
            pos = idx + offset_from_idx
            if pos < len(readings):
                v = readings[pos].get(field)
                if v is not None:
                    return float(v)
            v0 = anchor.get(field)
            return float(v0) if v0 is not None else 0.0

        def roll6(field: str) -> float:
            end = min(idx + 6, len(readings))
            vals = [
                float(readings[i].get(field))
                for i in range(idx, end)
                if readings[i].get(field) is not None
            ]
            if not vals:
                return val_at(0, field)
            return round(mean(vals), 3)

        features = {
            "station": station,
            "target_timestamp": target_ts.isoformat(),
            # Time features for target hour
            "hour": hour,
            "dayofweek": dow,
            "month": month,
            "is_weekend": int(dow >= 5),
            "hour_sin": math.sin(2 * math.pi * hour / 24),
            "hour_cos": math.cos(2 * math.pi * hour / 24),
            "doy_sin": math.sin(2 * math.pi * dow / 7),
            "doy_cos": math.cos(2 * math.pi * dow / 7),
        }

        # Notice: predicting target t_target from anchor t (= readings[idx]):
        # lag1 is readings[idx], lag3 is readings[idx+2], lag24 is readings[idx+23]
        for p in POLLUTANTS:
            l1 = val_at(0, p)
            l3 = val_at(2, p)
            l24 = val_at(23, p)
            r6 = roll6(p)

            features[f"{p}_lag1"] = l1
            features[f"{p}_lag3"] = l3
            features[f"{p}_lag24"] = l24
            features[f"{p}_roll6_mean"] = r6
            features[f"{p}_diff1_3"] = round(l1 - l3, 3)
            features[f"{p}_diff1_roll6"] = round(l1 - r6, 3)
            features[f"{p}_diff1_24"] = round(l1 - l24, 3)

        return features

    def build_features(self, station: str, idx: int = 0) -> dict:
        readings = sensor_repository.get_recent_readings(station, limit=48)
        return self.build_features_from_readings(station, readings, idx=idx)


feature_engineering_service = FeatureEngineeringService()
