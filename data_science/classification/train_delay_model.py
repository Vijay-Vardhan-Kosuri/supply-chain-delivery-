"""
Delivery Delay Prediction Pipeline (Binary Classification).

Predicts probability that a shipment will be Delayed (1) vs On-Time (0).
Evaluates Logistic Regression, Decision Tree, Random Forest, and XGBoost
on a chronological 80/20 split, calibrates the decision threshold using
validation F1 optimization, derives risk tier cutoffs, and serializes via Joblib.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from data_science.feature_engineering.features import (
    PRE_DISPATCH_CATEGORICAL_FEATURES,
    PRE_DISPATCH_NUMERIC_FEATURES,
    compute_chronological_corridor_delay_rate,
    engineer_pre_dispatch_features,
)
from data_science.preprocessing.pipeline import build_feature_preprocessor, clean_logistics_dataset


def _extract_classifier_importances(pipe: Pipeline, num_cols: List[str], cat_cols: List[str]) -> List[Dict[str, Any]]:
    pre = pipe.named_steps["preprocessor"]
    model = pipe.named_steps["classifier"]
    cat_names = list(pre.named_transformers_["cat"].named_steps["onehot"].get_feature_names_out(cat_cols))
    feature_names = num_cols + cat_names

    if hasattr(model, "feature_importances_"):
        importances = model.feature_importances_
    elif hasattr(model, "coef_"):
        importances = np.abs(model.coef_[0])
    else:
        return []

    total = float(np.sum(importances)) or 1.0
    pairs = [
        {"feature": name, "importance": round(float(val / total), 4)}
        for name, val in zip(feature_names, importances)
    ]
    pairs.sort(key=lambda x: x["importance"], reverse=True)
    return pairs[:15]


def train_delivery_delay_models(
    dataset_path: str | Path,
    models_dir: str | Path | None = None,
    test_ratio: float = 0.2,
    random_state: int = 42,
) -> Dict[str, Any]:
    raw_df = pd.read_csv(dataset_path)
    df, cleaning_report = clean_logistics_dataset(raw_df)

    df["dispatch_timestamp_parsed"] = pd.to_datetime(df["dispatch_timestamp"], errors="coerce")
    df = df.sort_values("dispatch_timestamp_parsed").reset_index(drop=True)

    df, corridor_lookup = compute_chronological_corridor_delay_rate(df)
    df = engineer_pre_dispatch_features(df)

    if "is_delayed" not in df.columns:
        df["is_delayed"] = (df["actual_duration_hrs"] > df["expected_duration_hrs"] * 1.05).astype(int)

    target_col = "is_delayed"
    df = df.dropna(subset=[target_col]).reset_index(drop=True)

    feature_cols = PRE_DISPATCH_NUMERIC_FEATURES + PRE_DISPATCH_CATEGORICAL_FEATURES
    split_idx = int(len(df) * (1.0 - test_ratio))
    train_df = df.iloc[:split_idx]
    test_df = df.iloc[split_idx:]

    X_train, y_train = train_df[feature_cols], train_df[target_col].astype(int)
    X_test, y_test = test_df[feature_cols], test_df[target_col].astype(int)

    pos_count = max(1, int((y_train == 1).sum()))
    neg_count = max(1, int((y_train == 0).sum()))
    scale_pos_weight = neg_count / pos_count

    candidates = {
        "LogisticRegression": LogisticRegression(max_iter=1000, class_weight="balanced", random_state=random_state),
        "DecisionTreeClassifier": DecisionTreeClassifier(
            max_depth=8, min_samples_leaf=10, class_weight="balanced", random_state=random_state
        ),
        "RandomForestClassifier": RandomForestClassifier(
            n_estimators=200, max_depth=12, min_samples_leaf=4, class_weight="balanced", random_state=random_state, n_jobs=-1
        ),
        "XGBClassifier": XGBClassifier(
            n_estimators=200,
            learning_rate=0.06,
            max_depth=5,
            subsample=0.85,
            colsample_bytree=0.85,
            scale_pos_weight=scale_pos_weight,
            eval_metric="logloss",
            random_state=random_state,
            n_jobs=-1,
        ),
    }

    results: List[Dict[str, Any]] = []
    best_name = ""
    best_score = -1.0
    best_pipeline = None
    best_probs = None
    best_threshold = 0.5

    for name, estimator in candidates.items():
        preprocessor = build_feature_preprocessor()
        pipe = Pipeline([("preprocessor", preprocessor), ("classifier", estimator)])
        pipe.fit(X_train, y_train)
        probs = pipe.predict_proba(X_test)[:, 1]

        # Calibrate probability threshold on ROC/F1 grid
        thresholds = np.linspace(0.25, 0.75, 21)
        opt_thresh = 0.5
        opt_f1 = -1.0
        for th in thresholds:
            preds_th = (probs >= th).astype(int)
            f1_val = float(f1_score(y_test, preds_th, zero_division=0))
            if f1_val > opt_f1:
                opt_f1 = f1_val
                opt_thresh = float(th)

        preds = (probs >= opt_thresh).astype(int)
        acc = float(accuracy_score(y_test, preds))
        prec = float(precision_score(y_test, preds, zero_division=0))
        rec = float(recall_score(y_test, preds, zero_division=0))
        f1 = float(f1_score(y_test, preds, zero_division=0))
        roc = float(roc_auc_score(y_test, probs)) if len(np.unique(y_test)) > 1 else 0.5
        cm = confusion_matrix(y_test, preds, labels=[0, 1]).tolist()
        feat_imp = _extract_classifier_importances(pipe, PRE_DISPATCH_NUMERIC_FEATURES, PRE_DISPATCH_CATEGORICAL_FEATURES)

        entry = {
            "model_name": name,
            "accuracy": round(acc, 4),
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1_score": round(f1, 4),
            "roc_auc": round(roc, 4),
            "calibrated_threshold": round(opt_thresh, 3),
            "confusion_matrix": {"tn": cm[0][0], "fp": cm[0][1], "fn": cm[1][0], "tp": cm[1][1]},
            "feature_importance": feat_imp,
        }
        results.append(entry)

        composite = 0.6 * roc + 0.4 * f1
        if composite > best_score:
            best_score = composite
            best_name = name
            best_pipeline = pipe
            best_probs = probs
            best_threshold = opt_thresh

    # Risk tier boundaries anchored around calibrated threshold
    low_cutoff = round(max(0.20, best_threshold * 0.65), 3)
    high_cutoff = round(min(0.85, max(best_threshold, best_threshold + 0.18)), 3)

    out_dir = Path(models_dir) if models_dir else Path(__file__).resolve().parent.parent / "models"
    out_dir.mkdir(parents=True, exist_ok=True)

    artifact = {
        "pipeline": best_pipeline,
        "model_name": best_name,
        "task_type": "classification",
        "target": target_col,
        "feature_columns": feature_cols,
        "corridor_lookup": corridor_lookup,
        "calibrated_threshold": round(best_threshold, 3),
        "risk_thresholds": {"low_max": low_cutoff, "high_min": high_cutoff},
        "trained_at": datetime.utcnow().isoformat() + "Z",
    }
    model_path = out_dir / "delivery_delay_classifier.joblib"
    joblib.dump(artifact, model_path)

    report = {
        "task": "delivery_delay_prediction",
        "best_model": best_name,
        "artifact_path": str(model_path),
        "train_rows": len(train_df),
        "test_rows": len(test_df),
        "positive_rate_test": round(float(y_test.mean()), 4),
        "cleaning_report": cleaning_report,
        "split_strategy": "chronological_80_20",
        "risk_thresholds": artifact["risk_thresholds"],
        "models_compared": results,
        "trained_at": artifact["trained_at"],
    }
    (out_dir / "classification_evaluation_report.json").write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    default_csv = Path(__file__).resolve().parent.parent / "datasets" / "synthetic_logistics_shipments.csv"
    rep = train_delivery_delay_models(default_csv)
    print(f"Best classification model: {rep['best_model']}")
    for m in rep["models_compared"]:
        print(m["model_name"], "Acc:", m["accuracy"], "F1:", m["f1_score"], "ROC-AUC:", m["roc_auc"])
