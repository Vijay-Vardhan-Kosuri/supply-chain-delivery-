"""
Data Science Feature Engineering Module (Leakage-Free).

All features engineered here strictly depend ONLY on information available at or
before shipment dispatch / prediction time. Post-delivery attributes such as
`actual_duration_hrs`, `actual_route_km`, `delivery_timestamp`, and final
`delivery_status` are NEVER allowed as model inputs.
"""

from __future__ import annotations

import math
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

PRE_DISPATCH_NUMERIC_FEATURES: List[str] = [
    "route_distance_km",
    "haversine_km",
    "weight_kg",
    "log_weight_kg",
    "volume_cm3",
    "warehouse_processing_hrs",
    "previous_attempts",
    "dispatch_hour",
    "dispatch_dayofweek",
    "dispatch_month",
    "is_weekend",
    "is_peak_hour",
    "is_inter_region",
    "historical_corridor_delay_rate",
    "expected_duration_hrs",
]

PRE_DISPATCH_CATEGORICAL_FEATURES: List[str] = [
    "origin_region",
    "destination_region",
    "priority",
    "vehicle_type",
    "weather_condition",
    "traffic_level",
]

LEAKAGE_COLUMNS = {
    "actual_duration_hrs",
    "actual_route_km",
    "delivery_timestamp",
    "delivery_status",
    "is_delayed",
}


def vectorized_haversine(lat1: pd.Series, lon1: pd.Series, lat2: pd.Series, lon2: pd.Series) -> pd.Series:
    r = 6371.0
    phi1 = np.radians(lat1.astype(float))
    phi2 = np.radians(lat2.astype(float))
    dphi = np.radians(lat2.astype(float) - lat1.astype(float))
    dlam = np.radians(lon2.astype(float) - lon1.astype(float))
    a = np.sin(dphi / 2.0) ** 2 + np.cos(phi1) * np.cos(phi2) * np.sin(dlam / 2.0) ** 2
    return 2.0 * r * np.arctan2(np.sqrt(a), np.sqrt(1.0 - a))


def compute_chronological_corridor_delay_rate(
    df: pd.DataFrame,
    prior_rate: float = 0.25,
    smoothing: float = 10.0,
) -> Tuple[pd.DataFrame, Dict[str, float]]:
    """
    Computes historical route delay rate using ONLY strictly past records
    (expanding window shifted by 1) when `is_delayed` is available during training,
    and outputs a corridor lookup table for inference time.
    """
    df = df.copy()
    corridor = df["origin_region"].astype(str) + "->" + df["destination_region"].astype(str)
    df["_corridor"] = corridor

    if "is_delayed" in df.columns:
        df = df.sort_values("dispatch_timestamp").reset_index(drop=True)
        # Expanding sum and count excluding current row to avoid target leakage
        grp = df.groupby("_corridor")["is_delayed"]
        cum_sum = grp.cumsum() - df["is_delayed"]
        cum_cnt = grp.cumcount()
        df["historical_corridor_delay_rate"] = (
            (cum_sum + smoothing * prior_rate) / (cum_cnt + smoothing)
        ).round(4)

        corridor_stats = (
            df.groupby("_corridor")["is_delayed"]
            .agg(["sum", "count"])
            .apply(lambda r: round(float((r["sum"] + smoothing * prior_rate) / (r["count"] + smoothing)), 4), axis=1)
            .to_dict()
        )
    else:
        df["historical_corridor_delay_rate"] = prior_rate
        corridor_stats = {}

    df.drop(columns=["_corridor"], inplace=True)
    return df, corridor_stats


def engineer_pre_dispatch_features(
    df: pd.DataFrame,
    corridor_lookup: Dict[str, float] | None = None,
    default_corridor_rate: float = 0.25,
) -> pd.DataFrame:
    """
    Transform raw shipment dataframe into leakage-free pre-dispatch features.
    """
    out = df.copy()

    # Parse timestamps safely
    dt = pd.to_datetime(out["dispatch_timestamp"], errors="coerce")
    dt = dt.fillna(pd.Timestamp("2026-06-01 10:00:00"))

    out["dispatch_hour"] = dt.dt.hour
    out["dispatch_dayofweek"] = dt.dt.dayofweek
    out["dispatch_month"] = dt.dt.month
    out["is_weekend"] = (out["dispatch_dayofweek"] >= 5).astype(int)
    out["is_peak_hour"] = (
        ((out["dispatch_hour"] >= 8) & (out["dispatch_hour"] <= 11))
        | ((out["dispatch_hour"] >= 17) & (out["dispatch_hour"] <= 21))
    ).astype(int)

    # Geospatial distance
    if {"origin_lat", "origin_lon", "destination_lat", "destination_lon"}.issubset(out.columns):
        out["haversine_km"] = vectorized_haversine(
            out["origin_lat"], out["origin_lon"], out["destination_lat"], out["destination_lon"]
        ).round(2)
    else:
        out["haversine_km"] = out["route_distance_km"] / 1.25

    out["route_distance_km"] = pd.to_numeric(out["route_distance_km"], errors="coerce").fillna(out["haversine_km"] * 1.25)
    out["weight_kg"] = pd.to_numeric(out["weight_kg"], errors="coerce").fillna(10.0).clip(lower=0.1)
    out["log_weight_kg"] = np.log1p(out["weight_kg"])
    out["volume_cm3"] = pd.to_numeric(out.get("volume_cm3", out["weight_kg"] * 2500), errors="coerce").fillna(
        out["weight_kg"] * 2500
    )
    out["warehouse_processing_hrs"] = pd.to_numeric(out.get("warehouse_processing_hrs", 1.5), errors="coerce").fillna(1.5)
    out["previous_attempts"] = pd.to_numeric(out.get("previous_attempts", 0), errors="coerce").fillna(0).astype(int)
    out["expected_duration_hrs"] = pd.to_numeric(
        out.get("expected_duration_hrs", (out["route_distance_km"] / 45.0) + 2.0), errors="coerce"
    ).fillna((out["route_distance_km"] / 45.0) + 2.0)

    out["origin_region"] = out.get("origin_region", "North").fillna("North").astype(str)
    out["destination_region"] = out.get("destination_region", "North").fillna("North").astype(str)
    out["is_inter_region"] = (out["origin_region"] != out["destination_region"]).astype(int)

    for col, default in [
        ("priority", "Standard"),
        ("vehicle_type", "Cargo Van"),
        ("weather_condition", "Clear"),
        ("traffic_level", "Moderate"),
    ]:
        out[col] = out.get(col, default).fillna(default).astype(str)

    if corridor_lookup is not None:
        corridor = out["origin_region"] + "->" + out["destination_region"]
        out["historical_corridor_delay_rate"] = corridor.map(corridor_lookup).fillna(default_corridor_rate)
    elif "historical_corridor_delay_rate" not in out.columns:
        out["historical_corridor_delay_rate"] = default_corridor_rate

    return out
