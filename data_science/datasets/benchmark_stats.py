"""Summary statistics utility for synthetic and uploaded logistics datasets."""

import pandas as pd


def compute_benchmark_summary(df: pd.DataFrame) -> dict:
    if df.empty:
        return {"rows": 0, "delay_rate": 0.0, "avg_distance_km": 0.0}
    delay_rate = round(float(df["is_delayed"].mean()), 4) if "is_delayed" in df.columns else 0.0
    avg_dist = round(float(df["route_distance_km"].mean()), 2) if "route_distance_km" in df.columns else 0.0
    return {"rows": int(len(df)), "delay_rate": delay_rate, "avg_distance_km": avg_dist}
