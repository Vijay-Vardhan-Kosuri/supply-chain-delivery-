"""
High-Risk Delivery Zone Detection Pipeline (Clustering & Geospatial Risk Analysis).

Uses KMeans and DBSCAN spatial clustering on historical delivery coordinates
combined with delay & failure rate aggregation to detect high-risk delivery hotspots.

Documented Risk Score Formula (0 to 100):
    risk_score = 100 * (0.50 * delay_rate + 0.35 * failure_rate + 0.15 * normalized_density)
Where:
    - delay_rate = delayed_shipments / total_shipments_in_zone
    - failure_rate = failed_or_returned_shipments / total_shipments_in_zone
    - normalized_density = zone_shipments / max_zone_shipments
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN, KMeans
from sklearn.metrics import silhouette_score

from data_science.preprocessing.pipeline import clean_logistics_dataset


def detect_high_risk_zones(
    dataset_path: str | Path,
    models_dir: str | Path | None = None,
    n_kmeans_clusters: int = 12,
    dbscan_eps_km: float = 18.0,
    dbscan_min_samples: int = 12,
) -> Dict[str, Any]:
    raw_df = pd.read_csv(dataset_path)
    df, _ = clean_logistics_dataset(raw_df)

    if "is_delayed" not in df.columns:
        df["is_delayed"] = (df["actual_duration_hrs"] > df["expected_duration_hrs"] * 1.05).astype(int)

    df["is_failed"] = df["delivery_status"].isin(["Delivery Attempt Failed", "Returned to Origin"]).astype(int)

    coords = df[["destination_lat", "destination_lon"]].astype(float).values

    # 1. K-Means macro-zone clustering
    k = min(n_kmeans_clusters, max(2, len(df) // 20))
    kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
    df["kmeans_cluster"] = kmeans.fit_predict(coords)
    sil_score = round(float(silhouette_score(coords, df["kmeans_cluster"])), 4) if len(df) > k else 0.0

    # 2. DBSCAN spatial hotspot clustering (using haversine radians) on problematic deliveries
    problem_df = df[(df["is_delayed"] == 1) | (df["is_failed"] == 1)].copy()
    dbscan_hotspots: List[Dict[str, Any]] = []
    if len(problem_df) >= dbscan_min_samples:
        rad_coords = np.radians(problem_df[["destination_lat", "destination_lon"]].astype(float).values)
        eps_rad = dbscan_eps_km / 6371.0
        db = DBSCAN(eps=eps_rad, min_samples=dbscan_min_samples, metric="haversine")
        problem_df["dbscan_cluster"] = db.fit_predict(rad_coords)

        for cid, grp in problem_df[problem_df["dbscan_cluster"] >= 0].groupby("dbscan_cluster"):
            dbscan_hotspots.append(
                {
                    "hotspot_id": f"DBSCAN-{int(cid) + 1:02d}",
                    "center_lat": round(float(grp["destination_lat"].mean()), 5),
                    "center_lon": round(float(grp["destination_lon"].mean()), 5),
                    "city": str(grp["destination_city"].mode().iloc[0]) if "destination_city" in grp.columns else "Zone",
                    "region": str(grp["destination_region"].mode().iloc[0]) if "destination_region" in grp.columns else "All",
                    "incident_count": int(len(grp)),
                    "failed_count": int(grp["is_failed"].sum()),
                    "delayed_count": int(grp["is_delayed"].sum()),
                }
            )
        dbscan_hotspots.sort(key=lambda x: x["incident_count"], reverse=True)

    # Aggregate K-Means zone risk profiles
    max_vol = max(1, int(df.groupby("kmeans_cluster").size().max()))
    zones: List[Dict[str, Any]] = []
    for cid, grp in df.groupby("kmeans_cluster"):
        total = int(len(grp))
        delayed = int(grp["is_delayed"].sum())
        failed = int(grp["is_failed"].sum())
        delay_rate = delayed / total
        fail_rate = failed / total
        norm_vol = total / max_vol

        risk_score = round(100.0 * (0.50 * delay_rate + 0.35 * fail_rate + 0.15 * norm_vol), 2)
        if risk_score >= 34.0:
            risk_level = "High Risk"
        elif risk_score >= 21.0:
            risk_level = "Medium Risk"
        else:
            risk_level = "Low Risk"

        zones.append(
            {
                "zone_id": f"ZONE-{int(cid) + 1:02d}",
                "center_lat": round(float(grp["destination_lat"].mean()), 5),
                "center_lon": round(float(grp["destination_lon"].mean()), 5),
                "primary_city": str(grp["destination_city"].mode().iloc[0]) if "destination_city" in grp.columns else f"Cluster {cid}",
                "region": str(grp["destination_region"].mode().iloc[0]) if "destination_region" in grp.columns else "Unknown",
                "total_shipments": total,
                "delayed_shipments": delayed,
                "failed_shipments": failed,
                "delay_rate_pct": round(delay_rate * 100, 2),
                "failure_rate_pct": round(fail_rate * 100, 2),
                "avg_duration_hrs": round(float(grp["actual_duration_hrs"].mean()), 2),
                "risk_score": risk_score,
                "risk_level": risk_level,
            }
        )

    zones.sort(key=lambda z: z["risk_score"], reverse=True)

    out_dir = Path(models_dir) if models_dir else Path(__file__).resolve().parent.parent / "models"
    out_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump({"kmeans": kmeans, "zones": zones}, out_dir / "zone_clustering.joblib")

    report = {
        "task": "high_risk_zone_detection",
        "risk_formula": "100 * (0.50 * delay_rate + 0.35 * failure_rate + 0.15 * normalized_volume)",
        "kmeans_clusters": k,
        "kmeans_silhouette_score": sil_score,
        "dbscan_eps_km": dbscan_eps_km,
        "dbscan_hotspots_count": len(dbscan_hotspots),
        "zones": zones,
        "dbscan_hotspots": dbscan_hotspots,
        "generated_at": datetime.utcnow().isoformat() + "Z",
    }
    (out_dir / "zone_risk_report.json").write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    default_csv = Path(__file__).resolve().parent.parent / "datasets" / "synthetic_logistics_shipments.csv"
    rep = detect_high_risk_zones(default_csv)
    print(f"Detected {len(rep['zones'])} zones (silhouette={rep['kmeans_silhouette_score']}), {rep['dbscan_hotspots_count']} DBSCAN hotspots.")
