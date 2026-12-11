"""
Simulation Service

Provides physically-grounded + ML-consistent what-if AQI simulations.
"""

from copy import deepcopy
from typing import Optional

from app.core.cities import STATION_COORDINATES
from app.core.station_mapper import normalize_station
from app.repositories.location_history_repository import LocationHistoryRepository
from app.repositories.sensor_repository import sensor_repository
from app.services.forecast_service import forecast_service
from app.services.normalization_service import normalization_service
from app.services.snapshot_service import snapshot_service
from app.services.sync_service import sync_service


class SimulationService:
    def __init__(self):
        self.feature_mapping = {
            "traffic_change": ["no2", "co", "pm25"],
            "construction_change": ["pm10", "pm25"],
            "industry_change": ["so2", "co", "no2"],
        }
        # Sectoral contribution shares to each pollutant for physically realistic interventions
        self.sector_weights = {
            "traffic_change": {"no2": 0.65, "co": 0.55, "pm25": 0.30},
            "construction_change": {"pm10": 0.65, "pm25": 0.28},
            "industry_change": {"so2": 0.70, "co": 0.25, "no2": 0.20, "pm25": 0.18},
        }

    def apply_changes(
        self,
        payload: dict,
        traffic_change: float,
        construction_change: float,
        industry_change: float,
    ) -> dict:
        features = deepcopy(payload)

        # Accumulate fractional changes per pollutant respecting sector shares
        pollutant_factors = {p: 1.0 for p in ["pm25", "pm10", "no2", "so2", "co", "o3"]}
        changes = {
            "traffic_change": float(traffic_change),
            "construction_change": float(construction_change),
            "industry_change": float(industry_change),
        }

        for intervention, pct in changes.items():
            weights = self.sector_weights.get(intervention, {})
            for pollutant, share in weights.items():
                pollutant_factors[pollutant] += (pct / 100.0) * share

        for pollutant, factor in pollutant_factors.items():
            clamped_factor = max(0.1, min(3.0, factor))
            for suffix in ("_lag1", "_lag3", "_roll6_mean"):
                key = f"{pollutant}{suffix}"
                if key in features and features[key] is not None:
                    features[key] = round(float(features[key]) * clamped_factor, 3)

            # Recompute momentum diffs
            l1 = float(features.get(f"{pollutant}_lag1") or 0.0)
            l3 = float(features.get(f"{pollutant}_lag3") or l1)
            r6 = float(features.get(f"{pollutant}_roll6_mean") or l1)
            l24 = float(features.get(f"{pollutant}_lag24") or l1)
            features[f"{pollutant}_diff1_3"] = round(l1 - l3, 3)
            features[f"{pollutant}_diff1_roll6"] = round(l1 - r6, 3)
            features[f"{pollutant}_diff1_24"] = round(l1 - l24, 3)

        # Recompute implied CPCB AQI from modified pollutant state
        base_aqi = float(payload.get("AQI_lag1") or 0.0)
        orig_calc = normalization_service.calculate_cpcb_aqi(
            payload.get("pm25_lag1"),
            payload.get("pm10_lag1"),
            payload.get("no2_lag1"),
            payload.get("so2_lag1"),
            payload.get("o3_lag1"),
            payload.get("co_lag1"),
        )
        new_calc = normalization_service.calculate_cpcb_aqi(
            features.get("pm25_lag1"),
            features.get("pm10_lag1"),
            features.get("no2_lag1"),
            features.get("so2_lag1"),
            features.get("o3_lag1"),
            features.get("co_lag1"),
        )

        if orig_calc > 0 and base_aqi > 0:
            aqi_ratio = new_calc / orig_calc
            new_aqi = round(max(0.0, min(500.0, base_aqi * aqi_ratio)), 2)
        else:
            new_aqi = float(new_calc)

        features["AQI_lag1"] = new_aqi
        features["AQI_diff1_3"] = round(new_aqi - float(features.get("AQI_lag3") or new_aqi), 3)
        features["AQI_diff1_roll6"] = round(new_aqi - float(features.get("AQI_roll6_mean") or new_aqi), 3)
        features["AQI_diff1_24"] = round(new_aqi - float(features.get("AQI_lag24") or new_aqi), 3)
        return features

    def _build_snapshot(self, station: str) -> dict:
        recent = sensor_repository.get_recent_readings(station, limit=24)
        if not recent:
            city = normalize_station(station)
            coords = STATION_COORDINATES.get(station) or STATION_COORDINATES.get(city)
            if coords:
                sync_service.sync_station(station, coords["latitude"], coords["longitude"])
                recent = sensor_repository.get_recent_readings(station, limit=24)

        if recent:
            return snapshot_service.build_snapshot(station)

        latest = LocationHistoryRepository.latest(station)
        if latest:
            aqi = float(latest.get("aqi", 60.0))
            return {
                "station": station,
                "AQI_lag1": aqi,
                "AQI_lag3": aqi,
                "AQI_lag24": aqi,
                "AQI_roll6_mean": aqi,
                "pm25_lag1": float(latest.get("pm25", 20.0)),
                "pm10_lag1": float(latest.get("pm10", 40.0)),
                "co_lag1": float(latest.get("co", 300.0)),
                "no2_lag1": float(latest.get("no2", 15.0)),
                "so2_lag1": float(latest.get("so2", 5.0)),
                "o3_lag1": float(latest.get("o3", 25.0)),
            }

        return {
            "station": station,
            "AQI_lag1": 60.0,
            "AQI_lag3": 60.0,
            "AQI_lag24": 60.0,
            "AQI_roll6_mean": 60.0,
            "pm25_lag1": 20.0,
            "pm10_lag1": 40.0,
            "co_lag1": 300.0,
            "no2_lag1": 15.0,
            "so2_lag1": 5.0,
            "o3_lag1": 25.0,
        }

    def simulate(
        self,
        station: Optional[str] = None,
        traffic_change: float = 0,
        construction_change: float = 0,
        industry_change: float = 0,
        payload: Optional[dict] = None,
    ):
        snapshot = deepcopy(payload) if payload is not None else self._build_snapshot(station or "Kolkata")

        before = forecast_service.predict(snapshot)
        modified = self.apply_changes(
            snapshot,
            traffic_change,
            construction_change,
            industry_change,
        )
        after = forecast_service.predict(modified)

        difference = round(after["predicted_aqi"] - before["predicted_aqi"], 2)
        base_val = max(1.0, before["predicted_aqi"])
        percent_change = round((difference / base_val) * 100.0, 2)

        return {
            "before": before["predicted_aqi"],
            "after": after["predicted_aqi"],
            "difference": difference,
            "percent_change": percent_change,
        }


simulation_service = SimulationService()
