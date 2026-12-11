from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb

from app.clients.openweather_client import openweather_client
from app.core.logger import logger
from app.core.model_loader import loader
from app.core.preprocessor import preprocessor
from app.services.location_dataset_service import location_dataset_service
from app.services.location_feature_service import location_feature_service
from app.services.normalization_service import normalization_service


class ForecastService:
    MODEL_DIR = Path("models")

    def predict(self, features: dict) -> dict:
        loader.ensure_loaded()
        X = preprocessor.preprocess(features)
        dmatrix = xgb.DMatrix(X, feature_names=loader.feature_columns)

        delta = float(loader.booster.predict(dmatrix)[0])
        # Guardrail: hourly residual change cannot violently jump unrealistically in 1h
        delta = max(-45.0, min(45.0, delta))

        baseline = float(features.get("AQI_lag1") or 0.0)
        pred = max(0.0, min(500.0, baseline + delta))
        cat = normalization_service.get_category(round(pred))

        # Dynamic confidence based on stability of 6h rolling window
        diff_roll = abs(float(features.get("AQI_diff1_roll6") or 0.0))
        confidence = round(max(0.78, min(0.96, 0.95 - (diff_roll / 250.0))), 3)

        return {
            "predicted_aqi": round(pred, 2),
            "category": cat,
            "confidence": confidence,
            "delta": round(delta, 2),
        }

    def forecast_24h(
        self,
        station: str,
        readings: list,
        lat: Optional[float] = None,
        lon: Optional[float] = None,
    ) -> List[dict]:
        """
        Generates an accurate 24-hour hourly AQI trajectory by rolling the
        scale-invariant delta XGBoost model forward and blending synoptic
        OpenWeather atmospheric dispersion at longer horizons (> 4h).
        """
        if not readings:
            return []

        loader.ensure_loaded()

        # Fetch OpenWeather 96h atmospheric forecast if coordinates are provided
        ow_by_hour = {}
        if lat is not None and lon is not None:
            try:
                ow_resp = openweather_client.get_air_quality_forecast(lat, lon)
                for item in ow_resp.get("list", []):
                    c = item["components"]
                    ow_aqi = normalization_service.calculate_cpcb_aqi(
                        c.get("pm2_5"),
                        c.get("pm10"),
                        c.get("no2"),
                        c.get("so2"),
                        c.get("o3"),
                        c.get("co"),
                    )
                    dt = datetime.fromtimestamp(item["dt"]).replace(minute=0, second=0, microsecond=0)
                    ow_by_hour[dt] = float(ow_aqi)
            except Exception as e:
                logger.debug(f"OpenWeather forecast blend unavailable for {station}: {e}")

        from app.services.feature_engineering_service import feature_engineering_service

        # Maintain working buffer newest-first for autoregressive rolling
        sim_readings = [dict(r) for r in readings[:30]]
        trajectory = []

        latest_ts = (
            sim_readings[0].get("timestamp")
            or sim_readings[0].get("datetimeLocal")
            or datetime.now()
        )
        if isinstance(latest_ts, str):
            latest_ts = datetime.fromisoformat(latest_ts.replace("Z", ""))

        for step in range(1, 25):
            feats = feature_engineering_service.build_features_from_readings(
                station, sim_readings, idx=0
            )
            step_pred = self.predict(feats)
            ml_aqi = step_pred["predicted_aqi"]

            target_dt = latest_ts + timedelta(hours=step)
            target_hour = target_dt.replace(minute=0, second=0, microsecond=0)

            # Blend OpenWeather dispersion smoothly at medium/long horizons (0% at +1h, up to 45% at +24h)
            ow_aqi = ow_by_hour.get(target_hour)
            if ow_aqi is not None and step > 2:
                ow_weight = min(0.45, (step - 2) * 0.025)
                blended_aqi = (1.0 - ow_weight) * ml_aqi + ow_weight * ow_aqi
            else:
                blended_aqi = ml_aqi

            blended_aqi = round(max(0.0, min(500.0, blended_aqi)), 1)
            cat = normalization_service.get_category(round(blended_aqi))
            conf = round(max(0.70, step_pred["confidence"] - (step - 1) * 0.008), 2)
            spread = round(4.0 + step * 0.85, 1)

            trajectory.append(
                {
                    "horizon_hours": step,
                    "timestamp": target_dt.isoformat(),
                    "label": target_dt.strftime("%H:%M"),
                    "predicted_aqi": blended_aqi,
                    "category": cat,
                    "confidence": conf,
                    "lower_bound": round(max(0.0, blended_aqi - spread), 1),
                    "upper_bound": round(min(500.0, blended_aqi + spread), 1),
                }
            )

            # Scale simulated pollutant state proportionally for next autoregressive step
            prev_aqi = max(1.0, float(sim_readings[0].get("AQI") or 1.0))
            ratio = blended_aqi / prev_aqi
            next_row = {
                "timestamp": target_dt,
                "datetimeLocal": target_dt,
                "AQI": blended_aqi,
                "pm25": float(sim_readings[0].get("pm25") or 20.0) * ratio,
                "pm10": float(sim_readings[0].get("pm10") or 40.0) * ratio,
                "no2": float(sim_readings[0].get("no2") or 15.0) * (0.5 + 0.5 * ratio),
                "o3": float(sim_readings[0].get("o3") or 30.0),
                "co": float(sim_readings[0].get("co") or 300.0) * (0.5 + 0.5 * ratio),
                "so2": float(sim_readings[0].get("so2") or 5.0),
            }
            sim_readings.insert(0, next_row)

        return trajectory

    def forecast(self, location: str):
        """
        Location-level forecast endpoint using dedicated local model if trained,
        otherwise falls back to the global scale-invariant delta XGBoost model.
        """
        model_path = self.MODEL_DIR / f"{location.lower()}_regressor.joblib"
        feature_path = self.MODEL_DIR / f"{location.lower()}_features.joblib"

        df = location_dataset_service.build_dataset(location)
        if df is None or df.empty:
            return None

        if model_path.exists() and feature_path.exists():
            model = joblib.load(model_path)
            feature_cols = joblib.load(feature_path)
            df = location_feature_service.create_features(df)
            df_clean = df.ffill().bfill().fillna(0.0).reset_index(drop=True)
            if df_clean.empty:
                return None
            latest = df_clean.iloc[-1]
            row = {
                col: 0.0 if (latest.get(col) is None or pd.isna(latest.get(col))) else float(latest.get(col))
                for col in feature_cols
            }
            X = pd.DataFrame([row]).astype(float)
            pred = max(0.0, min(500.0, float(model.predict(X)[0])))
            return {
                "location": location,
                "predicted_aqi": round(pred, 2),
                "category": normalization_service.get_category(round(pred)),
                "based_on_records": len(df),
                "model_available": True,
            }

        # Global scale-invariant fallback using recent readings
        from app.services.feature_engineering_service import feature_engineering_service

        rows_newest_first = list(reversed(df.to_dict("records")))
        for r in rows_newest_first:
            if "AQI" not in r and "aqi" in r:
                r["AQI"] = r["aqi"]
        feats = feature_engineering_service.build_features_from_readings(
            location, rows_newest_first, idx=0
        )
        res = self.predict(feats)
        return {
            "location": location,
            "predicted_aqi": res["predicted_aqi"],
            "category": res["category"],
            "confidence": res["confidence"],
            "based_on_records": len(df),
            "model_available": True,
        }


forecast_service = ForecastService()
