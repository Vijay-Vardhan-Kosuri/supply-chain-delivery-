from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict

import joblib
import pandas as pd
from django.conf import settings
from django.utils import timezone

from data_science.feature_engineering.features import engineer_pre_dispatch_features
from data_science.geospatial.route_analyzer import haversine_km
from .models import MLModel, SystemThresholdConfig

_MODEL_CACHE: Dict[str, Any] = {}


def _load_artifact(artifact_path: str) -> Dict[str, Any]:
    path = Path(artifact_path)
    if not path.exists():
        raise FileNotFoundError(f"Serialized ML artifact not found: {artifact_path}")
    mtime = path.stat().st_mtime
    cached = _MODEL_CACHE.get(artifact_path)
    if cached and cached["mtime"] == mtime:
        return cached["artifact"]
    artifact = joblib.load(path)
    _MODEL_CACHE[artifact_path] = {"mtime": mtime, "artifact": artifact}
    return artifact


def _prepare_single_input_df(payload: Dict[str, Any], corridor_lookup: Dict[str, float]) -> pd.DataFrame:
    olat = float(payload.get("origin_lat", 28.6139))
    olon = float(payload.get("origin_lon", 77.2090))
    dlat = float(payload.get("destination_lat", 19.0760))
    dlon = float(payload.get("destination_lon", 72.8777))
    straight = haversine_km(olat, olon, dlat, dlon)
    dist = float(payload.get("route_distance_km") or max(5.0, round(straight * 1.24, 2)))
    weight = float(payload.get("weight_kg", 15.0))

    row = {
        "origin_lat": olat,
        "origin_lon": olon,
        "destination_lat": dlat,
        "destination_lon": dlon,
        "route_distance_km": dist,
        "weight_kg": weight,
        "volume_cm3": float(payload.get("volume_cm3") or weight * 2400.0),
        "origin_region": str(payload.get("origin_region", "North")),
        "destination_region": str(payload.get("destination_region", "West")),
        "priority": str(payload.get("priority", "Standard")),
        "vehicle_type": str(payload.get("vehicle_type", "Cargo Van")),
        "weather_condition": str(payload.get("weather_condition", "Clear")),
        "traffic_level": str(payload.get("traffic_level", "Moderate")),
        "warehouse_processing_hrs": float(payload.get("warehouse_processing_hrs", 1.5)),
        "previous_attempts": int(payload.get("previous_attempts", 0)),
        "expected_duration_hrs": float(payload.get("expected_duration_hrs") or round(dist / 45.0 + 3.0, 2)),
        "dispatch_timestamp": payload.get("dispatch_timestamp") or timezone.now().isoformat(),
    }
    raw_df = pd.DataFrame([row])
    return engineer_pre_dispatch_features(raw_df, corridor_lookup=corridor_lookup)


def predict_delivery_time(payload: Dict[str, Any]) -> Dict[str, Any]:
    active_model = MLModel.objects.filter(task_type="REGRESSION", is_active=True).first()
    artifact_path = (
        active_model.artifact_path
        if active_model and Path(active_model.artifact_path).exists()
        else str(Path(settings.ML_MODELS_DIR) / "delivery_time_regressor.joblib")
    )
    artifact = _load_artifact(artifact_path)
    df_feat = _prepare_single_input_df(payload, artifact.get("corridor_lookup", {}))
    X = df_feat[artifact["feature_columns"]]
    pred_hrs = float(artifact["pipeline"].predict(X)[0])
    pred_hrs = max(0.8, round(pred_hrs, 2))

    q10 = float(artifact.get("residual_q10_hrs", -5.0))
    q90 = float(artifact.get("residual_q90_hrs", 6.0))
    lower_hrs = max(0.5, round(pred_hrs + q10, 2))
    upper_hrs = max(pred_hrs + 0.5, round(pred_hrs + q90, 2))

    dispatch_dt = pd.to_datetime(df_feat["dispatch_timestamp"].iloc[0], errors="coerce")
    if pd.isna(dispatch_dt):
        dispatch_dt = timezone.now()
    elif dispatch_dt.tzinfo is None:
        dispatch_dt = timezone.make_aware(dispatch_dt.to_pydatetime())
    else:
        dispatch_dt = dispatch_dt.to_pydatetime()

    eta = dispatch_dt + timedelta(hours=pred_hrs)

    return {
        "ml_model": active_model,
        "model_name": active_model.algorithm if active_model else artifact.get("model_name", "Regressor"),
        "model_version": active_model.version if active_model else "1.0.0",
        "predicted_duration_hrs": pred_hrs,
        "uncertainty_lower_hrs": lower_hrs,
        "uncertainty_upper_hrs": upper_hrs,
        "uncertainty_note": "80% empirical validation residual interval (not a deterministic guarantee).",
        "estimated_delivery_at": eta,
        "computed_features": {
            "route_distance_km": float(df_feat["route_distance_km"].iloc[0]),
            "haversine_km": float(df_feat["haversine_km"].iloc[0]),
            "historical_corridor_delay_rate": float(df_feat["historical_corridor_delay_rate"].iloc[0]),
        },
    }


def predict_delay_risk(payload: Dict[str, Any]) -> Dict[str, Any]:
    active_model = MLModel.objects.filter(task_type="CLASSIFICATION", is_active=True).first()
    artifact_path = (
        active_model.artifact_path
        if active_model and Path(active_model.artifact_path).exists()
        else str(Path(settings.ML_MODELS_DIR) / "delivery_delay_classifier.joblib")
    )
    artifact = _load_artifact(artifact_path)
    df_feat = _prepare_single_input_df(payload, artifact.get("corridor_lookup", {}))
    X = df_feat[artifact["feature_columns"]]
    prob = float(artifact["pipeline"].predict_proba(X)[0, 1])
    prob = round(min(0.999, max(0.001, prob)), 4)

    cfg = SystemThresholdConfig.objects.filter(key="default").first()
    artifact_thresh = artifact.get("risk_thresholds", {"low_max": 0.25, "high_min": 0.55})
    low_max = cfg.low_risk_max_prob if cfg else artifact_thresh.get("low_max", 0.25)
    high_min = cfg.high_risk_min_prob if cfg else artifact_thresh.get("high_min", 0.55)
    decision_thresh = float(artifact.get("calibrated_threshold", 0.45))

    predicted_status = "Delayed" if prob >= decision_thresh else "On-Time"
    if prob >= high_min:
        risk_category = "High Risk"
        action = "Escalate to Operations Manager, pre-assign Express backup carrier or reroute around congested hub."
    elif prob >= low_max:
        risk_category = "Medium Risk"
        action = "Prioritize warehouse dock processing and monitor dispatch window closely."
    else:
        risk_category = "Low Risk"
        action = "Proceed with standard scheduled dispatch plan."

    # Explainable contributing signals based on actual input values & model feature importance
    factors = []
    if df_feat["traffic_level"].iloc[0] in ("High", "Severe"):
        factors.append(f"Traffic level is {df_feat['traffic_level'].iloc[0]}")
    if df_feat["weather_condition"].iloc[0] in ("Heavy Rain", "Dense Fog", "Light Rain"):
        factors.append(f"Weather condition: {df_feat['weather_condition'].iloc[0]}")
    if float(df_feat["historical_corridor_delay_rate"].iloc[0]) >= 0.35:
        factors.append(f"Corridor historical delay rate: {round(float(df_feat['historical_corridor_delay_rate'].iloc[0]) * 100, 1)}%")
    if float(df_feat["warehouse_processing_hrs"].iloc[0]) >= 2.2:
        factors.append(f"Elevated warehouse processing time ({df_feat['warehouse_processing_hrs'].iloc[0]} hrs)")
    if int(df_feat["previous_attempts"].iloc[0]) > 0:
        factors.append(f"Previous failed attempts: {int(df_feat['previous_attempts'].iloc[0])}")
    if int(df_feat["is_peak_hour"].iloc[0]) == 1:
        factors.append("Dispatched during peak urban traffic window")
    if not factors:
        factors.append(f"Corridor distance ({df_feat['route_distance_km'].iloc[0]} km) & baseline SLA window")

    top_model_features = (active_model.feature_importance[:6] if active_model and active_model.feature_importance else [])

    return {
        "ml_model": active_model,
        "model_name": active_model.algorithm if active_model else artifact.get("model_name", "Classifier"),
        "model_version": active_model.version if active_model else "1.0.0",
        "delay_probability": prob,
        "delay_probability_pct": round(prob * 100.0, 2),
        "calibrated_threshold": decision_thresh,
        "predicted_status": predicted_status,
        "risk_category": risk_category,
        "contributing_factors": factors,
        "top_model_features": top_model_features,
        "recommended_action": action,
    }
