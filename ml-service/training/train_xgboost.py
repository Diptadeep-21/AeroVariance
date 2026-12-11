"""
Train Scale-Invariant Residual (Delta) XGBoost Models

Trains:
1. Residual Delta AQI Regressor (predicts delta_AQI = AQI(t) - AQI_lag1)
   - Generalizes across all AQI regimes (0 to 500+) including winter peaks > 320
   - Exports ultra-fast native UBJSON booster (aqi_regressor.ubj) + feature_columns.json
2. Evaluates regression (RMSE, MAE, MAPE, R2) & CPCB category accuracy
3. Exports global TreeSHAP feature importance (via native XGBoost pred_contribs=True)
"""

import json
import logging

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import (
    accuracy_score,
    mean_absolute_error,
    mean_absolute_percentage_error,
    mean_squared_error,
    r2_score,
)

from training.config import (
    FEATURE_COLUMNS,
    FEATURE_COLUMNS_JSON,
    FEATURE_FILE,
    FEATURE_IMPORTANCE_JSON,
    METRICS_DIR,
    PROCESSED_DIR,
    REGRESSOR_MODEL,
    REGRESSOR_UBJ,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

POLLUTANTS = ["AQI", "pm25", "pm10", "no2", "o3", "co", "so2"]


def get_cpcb_category(aqi: float) -> str:
    if aqi <= 50:
        return "Good"
    if aqi <= 100:
        return "Satisfactory"
    if aqi <= 200:
        return "Moderate"
    if aqi <= 300:
        return "Poor"
    if aqi <= 400:
        return "Very Poor"
    return "Severe"


def add_momentum_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for p in POLLUTANTS:
        df[f"{p}_diff1_3"] = df[f"{p}_lag1"] - df[f"{p}_lag3"]
        df[f"{p}_diff1_roll6"] = df[f"{p}_lag1"] - df[f"{p}_roll6_mean"]
        df[f"{p}_diff1_24"] = df[f"{p}_lag1"] - df[f"{p}_lag24"]
    return df


def select_feature_columns(df: pd.DataFrame) -> list[str]:
    base_time = ["hour", "dayofweek", "month", "is_weekend", "hour_sin", "hour_cos", "doy_sin", "doy_cos"]
    pollutant_lags = [f"{p}_lag1" for p in POLLUTANTS if p != "AQI"]
    diffs = []
    for p in POLLUTANTS:
        diffs.extend([f"{p}_diff1_3", f"{p}_diff1_roll6", f"{p}_diff1_24"])
    cols = base_time + pollutant_lags + diffs
    return [c for c in cols if c in df.columns]


def load_dataset() -> pd.DataFrame:
    logger.info("Loading engineered dataset...")
    df = pd.read_csv(FEATURE_FILE)
    df["datetimeLocal"] = pd.to_datetime(df["datetimeLocal"])
    df = df.sort_values("datetimeLocal").reset_index(drop=True)
    df = add_momentum_features(df)
    logger.info(f"Dataset Shape: {df.shape}")
    return df


def main():
    logger.info("=" * 60)
    logger.info("Residual Delta XGBoost Training Pipeline")
    logger.info("=" * 60)

    df = load_dataset()
    feature_cols = select_feature_columns(df)
    logger.info(f"Selected {len(feature_cols)} scale-invariant features")

    cutoff = df["datetimeLocal"].quantile(0.80)
    train = df[df["datetimeLocal"] <= cutoff].copy()
    test = df[df["datetimeLocal"] > cutoff].copy()

    X_train = train[feature_cols].astype(float)
    X_test = test[feature_cols].astype(float)

    y_train_delta = (train["AQI"] - train["AQI_lag1"]).astype(float)
    y_test_reg = test["AQI"].astype(float)

    reg = xgb.XGBRegressor(
        n_estimators=250,
        max_depth=4,
        learning_rate=0.05,
        subsample=0.85,
        colsample_bytree=0.85,
        reg_alpha=1.0,
        reg_lambda=3.0,
        random_state=42,
        n_jobs=-1,
    )
    reg.fit(X_train, y_train_delta)

    # Reconstruct AQI prediction: baseline AQI_lag1 + predicted delta
    pred_delta = reg.predict(X_test)
    pred_test = np.clip(test["AQI_lag1"].values + pred_delta, 0.0, 500.0)

    rmse = float(np.sqrt(mean_squared_error(y_test_reg, pred_test)))
    mae = float(mean_absolute_error(y_test_reg, pred_test))
    mape = float(mean_absolute_percentage_error(y_test_reg, pred_test))
    r2 = float(r2_score(y_test_reg, pred_test))

    actual_cats = [get_cpcb_category(v) for v in y_test_reg]
    pred_cats = [get_cpcb_category(v) for v in pred_test]
    cls_acc = float(accuracy_score(actual_cats, pred_cats))

    logger.info(f"Test RMSE: {rmse:.4f} | MAE: {mae:.4f} | MAPE: {mape:.4f} | R2: {r2:.4f} | Cat Acc: {cls_acc:.4f}")

    # Save native UBJSON booster (fast <5ms load) + JSON feature list + joblib compatibility artifacts
    REGRESSOR_UBJ.parent.mkdir(parents=True, exist_ok=True)
    reg.get_booster().save_model(str(REGRESSOR_UBJ))
    with open(FEATURE_COLUMNS_JSON, "w", encoding="utf-8") as f:
        json.dump(feature_cols, f, indent=2)

    joblib.dump(reg, REGRESSOR_MODEL)
    joblib.dump(feature_cols, FEATURE_COLUMNS)

    # Save metrics
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    with open(METRICS_DIR / "regression_metrics.json", "w", encoding="utf-8") as f:
        json.dump(
            {
                "RMSE": round(rmse, 4),
                "MAE": round(mae, 4),
                "MAPE": round(mape, 4),
                "R2": round(r2, 4),
            },
            f,
            indent=4,
        )

    with open(METRICS_DIR / "classification_metrics.json", "w", encoding="utf-8") as f:
        json.dump({"accuracy": round(cls_acc, 4)}, f, indent=4)

    # Compute global TreeSHAP feature importance natively via XGBoost pred_contribs=True
    dtest = xgb.DMatrix(X_test, feature_names=feature_cols)
    contribs = reg.get_booster().predict(dtest, pred_contribs=True)[:, :-1]
    mean_abs_shap = np.mean(np.abs(contribs), axis=0)
    imp_df = (
        pd.DataFrame({"feature": feature_cols, "importance": mean_abs_shap})
        .sort_values("importance", ascending=False)
        .reset_index(drop=True)
    )
    imp_df.to_csv(METRICS_DIR / "feature_importance.csv", index=False)

    FEATURE_IMPORTANCE_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(FEATURE_IMPORTANCE_JSON, "w", encoding="utf-8") as f:
        json.dump(imp_df.to_dict("records"), f, indent=4)

    # Save test predictions CSV
    out = test[["location_name", "datetimeLocal", "AQI", "AQI_category"]].copy()
    out["AQI_pred"] = pred_test
    out["AQI_error"] = out["AQI"] - out["AQI_pred"]
    out["AQI_category_pred"] = pred_cats
    out["AQI_correct"] = out["AQI_category"] == out["AQI_category_pred"]
    out.to_csv(PROCESSED_DIR / "test_predictions.csv", index=False)

    logger.info(f"Saved UBJSON booster -> {REGRESSOR_UBJ}")
    logger.info("Training Pipeline Complete.")


if __name__ == "__main__":
    main()
