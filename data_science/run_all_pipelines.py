"""
Reproducible Master Runner for All LogiSense Data Science & ML Pipelines.

Executes:
1. Synthetic benchmark dataset generation (if not present or forced).
2. Dataset validation & quality profiling.
3. Delivery Time Prediction (Regression: LR, RF, GB, XGBoost).
4. Delivery Delay Prediction (Classification: LogReg, DT, RF, XGBoost).
5. High-Risk Delivery Zone Detection (KMeans + DBSCAN clustering).
6. Route Efficiency & Corridor Geospatial Analytics.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pandas as pd

from data_science.classification.train_delay_model import train_delivery_delay_models
from data_science.clustering.zone_detection import detect_high_risk_zones
from data_science.datasets.generate_dataset import generate_synthetic_logistics_dataset
from data_science.geospatial.route_analyzer import analyze_route_efficiency
from data_science.preprocessing.pipeline import validate_and_profile_dataset
from data_science.regression.train_time_model import train_delivery_time_models


def run_all(force_regenerate: bool = False) -> dict:
    ds_path = ROOT_DIR / "data_science" / "datasets" / "synthetic_logistics_shipments.csv"
    models_dir = ROOT_DIR / "data_science" / "models"

    if force_regenerate or not ds_path.exists():
        ds_path = generate_synthetic_logistics_dataset(num_records=3500, output_dir=ds_path.parent)

    df = pd.read_csv(ds_path)
    quality = validate_and_profile_dataset(df)
    (models_dir).mkdir(parents=True, exist_ok=True)
    (models_dir / "dataset_quality_report.json").write_text(json.dumps(quality, indent=2))

    reg_report = train_delivery_time_models(ds_path, models_dir=models_dir)
    cls_report = train_delivery_delay_models(ds_path, models_dir=models_dir)
    zone_report = detect_high_risk_zones(ds_path, models_dir=models_dir)
    route_report = analyze_route_efficiency(ds_path, models_dir=models_dir)

    summary = {
        "dataset": str(ds_path),
        "quality_score": quality["quality_score"],
        "regression_best": reg_report["best_model"],
        "classification_best": cls_report["best_model"],
        "zones_detected": len(zone_report["zones"]),
        "corridors_analyzed": route_report["total_corridors_analyzed"],
    }
    return summary


if __name__ == "__main__":
    summary = run_all(force_regenerate=True)
    print(json.dumps(summary, indent=2))
