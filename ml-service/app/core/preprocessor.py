"""
Feature Preprocessor

Converts feature payload into an ordered, float32 model-ready DataFrame
matching loader.feature_columns without unnecessary runtime warnings.
"""

from typing import Dict

import pandas as pd

from app.core.model_loader import loader


class FeaturePreprocessor:
    def preprocess(self, payload: Dict) -> pd.DataFrame:
        loader.ensure_loaded()
        feature_columns = loader.feature_columns

        row = {}
        for feature in feature_columns:
            val = payload.get(feature, 0.0)
            try:
                fval = float(val) if val is not None else 0.0
                row[feature] = 0.0 if pd.isna(fval) else fval
            except (TypeError, ValueError):
                row[feature] = 0.0

        station = payload.get("station")
        if station:
            station_col = f"station_{station}"
            if station_col in row:
                row[station_col] = 1.0

        return pd.DataFrame([row], columns=feature_columns).astype("float32")


preprocessor = FeaturePreprocessor()
