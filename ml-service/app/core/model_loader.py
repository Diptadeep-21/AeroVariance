"""
Loads ML assets once into memory with thread-safe lazy/eager initialization.

Uses native XGBoost UBJSON booster + JSON feature definitions (eliminating
heavy runtime shap/sklearn/joblib imports and cutting model load time).
"""

import json
import threading
import time

from app.core.config import (
    FEATURE_COLUMNS_JSON,
    FEATURE_IMPORTANCE,
    REGRESSOR_UBJ,
)
from app.core.logger import logger


class ModelLoader:
    def __init__(self):
        self._lock = threading.Lock()
        self.booster = None
        self.regressor = None  # Alias for compatibility
        self.classifier = True  # Deterministic CPCB tier classifier active
        self.encoder = True
        self.feature_columns = None
        self.feature_importance = None
        self.explainer = None  # Native XGBoost TreeSHAP via pred_contribs=True
        self.load_time_ms: float | None = None

    def is_loaded(self) -> bool:
        return self.booster is not None and self.feature_columns is not None

    def ensure_loaded(self):
        if not self.is_loaded():
            self.load()

    def load(self):
        with self._lock:
            if self.is_loaded():
                return

            t0 = time.perf_counter()
            logger.info("Loading ML assets (UBJSON booster)...")

            import xgboost as xgb

            booster = xgb.Booster()
            booster.load_model(str(REGRESSOR_UBJ))

            with open(FEATURE_COLUMNS_JSON, encoding="utf-8") as f:
                feature_columns = json.load(f)

            feature_importance = []
            if FEATURE_IMPORTANCE.exists():
                with open(FEATURE_IMPORTANCE, encoding="utf-8") as f:
                    feature_importance = json.load(f)

            self.booster = booster
            self.regressor = booster
            self.feature_columns = feature_columns
            self.feature_importance = feature_importance
            self.explainer = booster
            self.load_time_ms = round((time.perf_counter() - t0) * 1000, 2)

            logger.info(
                f"ML assets loaded successfully in {self.load_time_ms} ms "
                f"({len(feature_columns)} features)."
            )


loader = ModelLoader()
