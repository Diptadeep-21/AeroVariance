from datetime import datetime

import xgboost as xgb

from app.core.model_loader import loader
from app.core.preprocessor import preprocessor
from app.repositories.sensor_repository import sensor_repository
from app.repositories.shap_repository import shap_repository
from app.utils.mongo import serialize


class ShapService:
    def generate_station(
        self,
        station,
        features,
        forecast,
    ):
        loader.ensure_loaded()
        X = preprocessor.preprocess(features)
        dmatrix = xgb.DMatrix(X, feature_names=loader.feature_columns)

        # Native XGBoost C++ TreeSHAP contributions (exact match to shap.TreeExplainer)
        contribs = loader.booster.predict(dmatrix, pred_contribs=True)[0][:-1]

        impacts = [
            {
                "feature": feature,
                "impact": round(float(contribs[i]), 3),
            }
            for i, feature in enumerate(loader.feature_columns)
        ]

        # Include baseline AQI_lag1 contribution context so users see the primary level anchor
        if "AQI_lag1" in features and features["AQI_lag1"] is not None:
            impacts.append(
                {
                    "feature": "AQI_lag1 (Baseline Anchor)",
                    "impact": round(float(features["AQI_lag1"]), 2),
                }
            )

        impacts.sort(key=lambda x: abs(x["impact"]), reverse=True)

        latest = sensor_repository.latest(station) or sensor_repository.get_latest_live(station)
        actual = None
        err = None
        correct = None

        if latest:
            actual = latest.get("aqi") if latest.get("aqi") is not None else latest.get("AQI")
            if actual is not None:
                err = round(abs(forecast["predicted_aqi"] - float(actual)), 2)
                correct = err <= 15

        doc = {
            "station": station,
            "timestamp": datetime.utcnow(),
            "actual_aqi": actual,
            "predicted_aqi": forecast["predicted_aqi"],
            "prediction_error": err,
            "prediction_correct": correct,
            "top_features": impacts[:6],
        }

        prev = shap_repository.get_latest(station)
        if prev and prev.get("predicted_aqi") == forecast["predicted_aqi"] and prev.get("actual_aqi") == actual:
            return serialize(prev)

        shap_repository.save(doc)
        return serialize(doc)


shap_service = ShapService()
