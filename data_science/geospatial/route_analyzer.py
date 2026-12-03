"""
Geospatial Route Intelligence & Corridor Efficiency Analyzer.

Calculates great-circle Haversine distances, optional OSRM road geometry/distance
(when reachable, with transparent fallback to circuity-adjusted road distance),
compares planned vs actual route distances, and flags inefficient corridors.
"""

from __future__ import annotations

import json
import math
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
import requests

from data_science.preprocessing.pipeline import clean_logistics_dataset


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2.0) ** 2
    return round(2.0 * r * math.atan2(math.sqrt(a), math.sqrt(1.0 - a)), 2)


def fetch_osrm_route(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    osrm_base_url: str = "https://router.project-osrm.org",
    timeout: float = 3.0,
) -> Dict[str, Any]:
    """
    Attempt to retrieve route geometry & distance from OSRM.
    Falls back cleanly to Haversine * 1.24 road circuity estimate if unreachable.
    Does NOT claim real-time live traffic awareness.
    """
    straight_km = haversine_km(origin_lat, origin_lon, dest_lat, dest_lon)
    url = f"{osrm_base_url.rstrip('/')}/route/v1/driving/{origin_lon},{origin_lat};{dest_lon},{dest_lat}?overview=full&geometries=geojson"
    try:
        resp = requests.get(url, timeout=timeout)
        if resp.status_code == 200:
            data = resp.json()
            routes = data.get("routes") or []
            if routes:
                r0 = routes[0]
                return {
                    "source": "OSRM",
                    "distance_km": round(r0["distance"] / 1000.0, 2),
                    "estimated_freeflow_hrs": round(r0["duration"] / 3600.0, 2),
                    "haversine_km": straight_km,
                    "geometry": [[c[1], c[0]] for c in r0["geometry"]["coordinates"]],
                    "traffic_note": "Free-flow OSRM road network estimate (no live traffic feed).",
                }
    except Exception:
        pass

    est_km = round(max(1.0, straight_km * 1.24), 2)
    return {
        "source": "Geospatial Corridor Fallback",
        "distance_km": est_km,
        "estimated_freeflow_hrs": round(est_km / 48.0, 2),
        "haversine_km": straight_km,
        "geometry": [[origin_lat, origin_lon], [dest_lat, dest_lon]],
        "traffic_note": "Estimated using Haversine distance with 1.24 road circuity factor (offline fallback).",
    }


def analyze_route_efficiency(
    dataset_path: str | Path,
    models_dir: str | Path | None = None,
) -> Dict[str, Any]:
    raw_df = pd.read_csv(dataset_path)
    df, _ = clean_logistics_dataset(raw_df)

    if "is_delayed" not in df.columns:
        df["is_delayed"] = (df["actual_duration_hrs"] > df["expected_duration_hrs"] * 1.05).astype(int)

    df["is_delivered"] = (df["delivery_status"] == "Delivered").astype(int)
    if "actual_route_km" not in df.columns:
        df["actual_route_km"] = df["route_distance_km"]
    df["detour_ratio"] = (df["actual_route_km"] / df["route_distance_km"].replace(0, 1)).clip(0.8, 3.0)

    df["corridor"] = df["origin_city"].astype(str) + " -> " + df["destination_city"].astype(str)

    corridors: List[Dict[str, Any]] = []
    for corridor_name, grp in df.groupby("corridor"):
        if len(grp) < 5:
            continue
        planned_km = float(grp["route_distance_km"].mean())
        actual_km = float(grp["actual_route_km"].mean())
        detour_pct = round(((actual_km - planned_km) / max(1.0, planned_km)) * 100.0, 2)
        delay_rate = round(float(grp["is_delayed"].mean() * 100.0), 2)
        success_rate = round(float(grp["is_delivered"].mean() * 100.0), 2)
        avg_dur = round(float(grp["actual_duration_hrs"].mean()), 2)
        exp_dur = round(float(grp["expected_duration_hrs"].mean()), 2)

        # Documented Efficiency Index (0-100): higher is better
        efficiency_score = round(
            max(0.0, min(100.0, 100.0 - (0.45 * delay_rate) - (1.8 * max(0.0, detour_pct)) - (0.3 * (100.0 - success_rate)))),
            2,
        )

        corridors.append(
            {
                "corridor": corridor_name,
                "origin_city": str(grp["origin_city"].iloc[0]),
                "destination_city": str(grp["destination_city"].iloc[0]),
                "origin_lat": round(float(grp["origin_lat"].mean()), 5),
                "origin_lon": round(float(grp["origin_lon"].mean()), 5),
                "destination_lat": round(float(grp["destination_lat"].mean()), 5),
                "destination_lon": round(float(grp["destination_lon"].mean()), 5),
                "shipment_volume": int(len(grp)),
                "avg_planned_km": round(planned_km, 2),
                "avg_actual_km": round(actual_km, 2),
                "detour_overhead_pct": detour_pct,
                "avg_expected_hrs": exp_dur,
                "avg_actual_hrs": avg_dur,
                "delay_rate_pct": delay_rate,
                "success_rate_pct": success_rate,
                "efficiency_score": efficiency_score,
                "is_inefficient": efficiency_score < 68.0 or detour_pct > 8.5 or delay_rate > 38.0,
            }
        )

    corridors.sort(key=lambda c: c["efficiency_score"])

    out_dir = Path(models_dir) if models_dir else Path(__file__).resolve().parent.parent / "models"
    out_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "task": "route_efficiency_analysis",
        "efficiency_formula": "100 - 0.45*delay_rate_pct - 1.8*max(0, detour_overhead_pct) - 0.3*(100 - success_rate_pct)",
        "total_corridors_analyzed": len(corridors),
        "inefficient_corridors_count": sum(1 for c in corridors if c["is_inefficient"]),
        "corridors": corridors,
        "generated_at": datetime.utcnow().isoformat() + "Z",
    }
    (out_dir / "route_efficiency_report.json").write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    default_csv = Path(__file__).resolve().parent.parent / "datasets" / "synthetic_logistics_shipments.csv"
    rep = analyze_route_efficiency(default_csv)
    print(f"Analyzed {rep['total_corridors_analyzed']} corridors; {rep['inefficient_corridors_count']} flagged inefficient.")
