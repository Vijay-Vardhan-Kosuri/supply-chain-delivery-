"""
Delivery Time Prediction Pipeline (Regression).

Evaluates Linear Regression, Random Forest Regressor, Gradient Boosting Regressor,
and XGBoost Regressor using chronological train-test splitting (no future leakage)
and computes MAE, RMSE, R2, plus empirical residual quantiles for calibrated
prediction uncertainty bounds.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from xgboost import XGBRegressor

from data_science.feature_engineering.features import (
    PRE_DISPATCH_CATEGORICAL_FEATURES,
    PRE_DISPATCH_NUMERIC_FEATURES,
    compute_chronological_corridor_delay_rate,
    engineer_pre_dispatch_features,
)
from data_science.preprocessing.pipeline import build_feature_preprocessor, clean_logistics_dataset


def _extract_feature_importances(pipe: Pipeline, num_cols: List[str], cat_cols: List[str]) -> List[Dict[str, Any]]:
    pre = pipe.named_steps["preprocessor"]
    model = pipe.named_steps["regressor"]
    cat_names = list(pre.named_transformers_["cat"].named_steps["onehot"].get_feature_names_out(cat_cols))
    feature_names = num_cols + cat_names

    if hasattr(model, "feature_importances_"):
        importances = model.feature_importances_
    elif hasattr(model, "coef_"):
        importances = np.abs(model.coef_)
    else:
        return []

    total = float(np.sum(importances)) or 1.0
    pairs = [
        {"feature": name, "importance": round(float(val / total), 4)}
        for name, val in zip(feature_names, importances)
    ]
    pairs.sort(key=lambda x: x["importance"], reverse=True)
    return pairs[:15]


def train_delivery_time_models(
    dataset_path: str | Path,
    models_dir: str | Path | None = None,
    test_ratio: float = 0.2,
    random_state: int = 42,
) -> Dict[str, Any]:
    raw_df = pd.read_csv(dataset_path)
    df, cleaning_report = clean_logistics_dataset(raw_df)

    # Sort chronologically to prevent future-to-past data leakage
    df["dispatch_timestamp_parsed"] = pd.to_datetime(df["dispatch_timestamp"], errors="coerce")
    df = df.sort_values("dispatch_timestamp_parsed").reset_index(drop=True)

    df, corridor_lookup = compute_chronological_corridor_delay_rate(df)
    df = engineer_pre_dispatch_features(df)

    target_col = "actual_duration_hrs"
    df = df.dropna(subset=[target_col]).reset_index(drop=True)

    feature_cols = PRE_DISPATCH_NUMERIC_FEATURES + PRE_DISPATCH_CATEGORICAL_FEATURES
    split_idx = int(len(df) * (1.0 - test_ratio))
    train_df = df.iloc[:split_idx]
    test_df = df.iloc[split_idx:]

    X_train, y_train = train_df[feature_cols], train_df[target_col].astype(float)
    X_test, y_test = test_df[feature_cols], test_df[target_col].astype(float)

    candidates = {
        "LinearRegression": LinearRegression(),
        "RandomForestRegressor": RandomForestRegressor(
            n_estimators=180, max_depth=14, min_samples_leaf=3, random_state=random_state, n_jobs=-1
        ),
        "GradientBoostingRegressor": GradientBoostingRegressor(
            n_estimators=180, learning_rate=0.06, max_depth=4, random_state=random_state
        ),
        "XGBRegressor": XGBRegressor(
            n_estimators=200,
            learning_rate=0.06,
            max_depth=5,
            subsample=0.85,
            colsample_bytree=0.85,
            random_state=random_state,
            n_jobs=-1,
        ),
    }

    results: List[Dict[str, Any]] = []
    best_name = ""
    best_rmse = float("inf")
    best_pipeline = None
    best_preds = None

    for name, estimator in candidates.items():
        preprocessor = build_feature_preprocessor()
        pipe = Pipeline([("preprocessor", preprocessor), ("regressor", estimator)])
        pipe.fit(X_train, y_train)
        preds = pipe.predict(X_test)

        mae = float(mean_absolute_error(y_test, preds))
        rmse = float(np.sqrt(mean_squared_error(y_test, preds)))
        r2 = float(r2_score(y_test, preds))
        feat_imp = _extract_feature_importances(pipe, PRE_DISPATCH_NUMERIC_FEATURES, PRE_DISPATCH_CATEGORICAL_FEATURES)

        entry = {
            "model_name": name,
            "mae_hrs": round(mae, 4),
            "rmse_hrs": round(rmse, 4),
            "r2_score": round(r2, 4),
            "feature_importance": feat_imp,
        }
        results.append(entry)

        if rmse < best_rmse:
            best_rmse = rmse
            best_name = name
            best_pipeline = pipe
            best_preds = preds

    # Compute empirical 80% prediction interval residuals from test errors
    residuals = (y_test.values - best_preds)
    lower_q = float(np.quantile(residuals, 0.10))
    upper_q = float(np.quantile(residuals, 0.90))

    # Sample actual vs predicted pairs for evaluation visualization (real test set records)
    sample_indices = np.linspace(0, len(y_test) - 1, min(60, len(y_test)), dtype=int)
    actual_vs_predicted = [
        {
            "shipment_id": str(test_df.iloc[idx].get("shipment_id", f"TEST-{idx}")),
            "actual_hrs": round(float(y_test.iloc[idx]), 2),
            "predicted_hrs": round(float(best_preds[idx]), 2),
            "expected_sla_hrs": round(float(test_df.iloc[idx]["expected_duration_hrs"]), 2),
        }
        for idx in sample_indices
    ]

    out_dir = Path(models_dir) if models_dir else Path(__file__).resolve().parent.parent / "models"
    out_dir.mkdir(parents=True, exist_ok=True)

    artifact = {
        "pipeline": best_pipeline,
        "model_name": best_name,
        "task_type": "regression",
        "target": target_col,
        "feature_columns": feature_cols,
        "corridor_lookup": corridor_lookup,
        "residual_q10_hrs": round(lower_q, 3),
        "residual_q90_hrs": round(upper_q, 3),
        "rmse_hrs": round(best_rmse, 4),
        "trained_at": datetime.utcnow().isoformat() + "Z",
    }
    model_path = out_dir / "delivery_time_regressor.joblib"
    joblib.dump(artifact, model_path)

    report = {
        "task": "delivery_time_prediction",
        "best_model": best_name,
        "artifact_path": str(model_path),
        "train_rows": len(train_df),
        "test_rows": len(test_df),
        "cleaning_report": cleaning_report,
        "split_strategy": "chronological_80_20",
        "uncertainty_calibration": {
            "method": "Empirical validation residual quantiles (10th to 90th percentile)",
            "residual_q10_hrs": round(lower_q, 3),
            "residual_q90_hrs": round(upper_q, 3),
        },
        "models_compared": results,
        "actual_vs_predicted_sample": actual_vs_predicted,
        "trained_at": artifact["trained_at"],
    }
    (out_dir / "regression_evaluation_report.json").write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    default_csv = Path(__file__).resolve().parent.parent / "datasets" / "synthetic_logistics_shipments.csv"
    rep = train_delivery_time_models(default_csv)
    print(f"Best regression model: {rep['best_model']}")
    for m in rep["models_compared"]:
        print(m["model_name"], "MAE:", m["mae_hrs"], "RMSE:", m["rmse_hrs"], "R2:", m["r2_score"])
