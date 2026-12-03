"""
Synthetic Logistics & Delivery Benchmark Dataset Generator.

IMPORTANT TRANSPARENCY NOTICE:
This module generates a clearly labeled SYNTHETIC benchmark dataset for
development, testing, and machine learning experimentation when live production
enterprise telemetry is not connected. It models realistic Indian supply-chain
corridors, hub coordinates, seasonal weather patterns, and vehicle constraints.
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd

HUBS: List[Dict] = [
    {"code": "DEL-HUB-01", "city": "Delhi NCR", "region": "North", "lat": 28.6139, "lon": 77.2090, "tier": 1, "congestion_base": 0.28},
    {"code": "MUM-HUB-01", "city": "Mumbai", "region": "West", "lat": 19.0760, "lon": 72.8777, "tier": 1, "congestion_base": 0.32},
    {"code": "BLR-HUB-01", "city": "Bengaluru", "region": "South", "lat": 12.9716, "lon": 77.5946, "tier": 1, "congestion_base": 0.30},
    {"code": "CHE-HUB-01", "city": "Chennai", "region": "South", "lat": 13.0827, "lon": 80.2707, "tier": 1, "congestion_base": 0.22},
    {"code": "HYD-HUB-01", "city": "Hyderabad", "region": "South", "lat": 17.3850, "lon": 78.4867, "tier": 1, "congestion_base": 0.20},
    {"code": "KOL-HUB-01", "city": "Kolkata", "region": "East", "lat": 22.5726, "lon": 88.3639, "tier": 1, "congestion_base": 0.26},
    {"code": "PUN-HUB-01", "city": "Pune", "region": "West", "lat": 18.5204, "lon": 73.8567, "tier": 2, "congestion_base": 0.21},
    {"code": "AMD-HUB-01", "city": "Ahmedabad", "region": "West", "lat": 23.0225, "lon": 72.5714, "tier": 2, "congestion_base": 0.18},
    {"code": "JAI-HUB-01", "city": "Jaipur", "region": "North", "lat": 26.9124, "lon": 75.7873, "tier": 2, "congestion_base": 0.17},
    {"code": "LKO-HUB-01", "city": "Lucknow", "region": "North", "lat": 26.8467, "lon": 80.9462, "tier": 2, "congestion_base": 0.23},
    {"code": "PAT-HUB-01", "city": "Patna", "region": "East", "lat": 25.5941, "lon": 85.1376, "tier": 3, "congestion_base": 0.34},
    {"code": "GUW-HUB-01", "city": "Guwahati", "region": "East", "lat": 26.1445, "lon": 91.7362, "tier": 3, "congestion_base": 0.36},
]

VEHICLE_TYPES = {
    "Two-Wheeler": {"avg_speed_kmh": 34.0, "max_weight_kg": 25.0, "cost_per_km": 4.5},
    "Cargo Van": {"avg_speed_kmh": 48.0, "max_weight_kg": 800.0, "cost_per_km": 14.0},
    "Light Truck": {"avg_speed_kmh": 52.0, "max_weight_kg": 3500.0, "cost_per_km": 24.0},
    "Heavy Linehaul": {"avg_speed_kmh": 56.0, "max_weight_kg": 18000.0, "cost_per_km": 42.0},
}

WEATHER_CONDITIONS = ["Clear", "Cloudy", "Light Rain", "Heavy Rain", "Dense Fog"]
TRAFFIC_LEVELS = ["Low", "Moderate", "High", "Severe"]
PRIORITIES = ["Standard", "Express", "Same-Day", "Economy"]


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def generate_synthetic_logistics_dataset(
    num_records: int = 3500,
    seed: int = 42,
    output_dir: str | Path | None = None,
) -> Path:
    """
    Generate a realistic, chronologically ordered synthetic shipment dataset
    suitable for training regression, classification, clustering, and route models.
    """
    rng = np.random.default_rng(seed)
    out_path = Path(output_dir) if output_dir else Path(__file__).resolve().parent
    out_path.mkdir(parents=True, exist_ok=True)

    start_dt = datetime(2026, 1, 1, 6, 0, 0)
    records = []

    # Create some persistent high-risk destination clusters (e.g., dense urban pockets / East-corridor bottlenecks)
    hotspot_hubs = {"PAT-HUB-01", "GUW-HUB-01", "MUM-HUB-01", "KOL-HUB-01"}

    for i in range(num_records):
        origin_idx = int(rng.integers(0, len(HUBS)))
        dest_idx = int(rng.integers(0, len(HUBS)))
        origin = HUBS[origin_idx]
        dest = HUBS[dest_idx]

        # Add realistic intra-city/last-mile coordinate jitter around hub
        origin_lat = round(origin["lat"] + float(rng.normal(0, 0.04)), 6)
        origin_lon = round(origin["lon"] + float(rng.normal(0, 0.04)), 6)

        # Concentrate some failure/delay hotspots in specific destination sub-zones
        if dest["code"] in hotspot_hubs and rng.random() < 0.55:
            dest_lat = round(dest["lat"] + float(rng.normal(0.06, 0.025)), 6)
            dest_lon = round(dest["lon"] + float(rng.normal(-0.05, 0.025)), 6)
        else:
            dest_lat = round(dest["lat"] + float(rng.normal(0, 0.07)), 6)
            dest_lon = round(dest["lon"] + float(rng.normal(0, 0.07)), 6)

        straight_km = haversine_km(origin_lat, origin_lon, dest_lat, dest_lon)
        if straight_km < 3.0:
            straight_km = float(rng.uniform(4.5, 28.0))
        circuity = float(rng.uniform(1.16, 1.38))
        planned_distance_km = round(straight_km * circuity, 2)

        # Priority & weight drive vehicle selection
        priority = str(rng.choice(PRIORITIES, p=[0.48, 0.28, 0.12, 0.12]))
        if planned_distance_km < 45:
            weight_kg = round(float(rng.lognormal(mean=1.4, sigma=0.85)), 2)
        else:
            weight_kg = round(float(rng.lognormal(mean=3.2, sigma=1.15)), 2)
        weight_kg = float(np.clip(weight_kg, 0.5, 14000.0))
        volume_cm3 = round(weight_kg * float(rng.uniform(1800, 4200)), 1)

        if weight_kg <= 20 and planned_distance_km <= 40:
            vehicle_type = "Two-Wheeler"
        elif weight_kg <= 650 and planned_distance_km <= 350:
            vehicle_type = str(rng.choice(["Cargo Van", "Light Truck"], p=[0.7, 0.3]))
        elif weight_kg <= 3000:
            vehicle_type = str(rng.choice(["Light Truck", "Heavy Linehaul"], p=[0.65, 0.35]))
        else:
            vehicle_type = "Heavy Linehaul"

        # Chronological timestamps across ~10 months
        offset_hours = (i / num_records) * (300 * 24) + float(rng.uniform(0, 4))
        dispatch_dt = start_dt + timedelta(hours=offset_hours)
        dispatch_hour = dispatch_dt.hour
        month = dispatch_dt.month

        # Seasonal weather (monsoon Jun-Sep, North India fog Dec-Feb)
        if month in (6, 7, 8, 9):
            weather = str(rng.choice(WEATHER_CONDITIONS, p=[0.25, 0.25, 0.28, 0.20, 0.02]))
        elif month in (12, 1, 2) and origin["region"] == "North":
            weather = str(rng.choice(WEATHER_CONDITIONS, p=[0.30, 0.22, 0.08, 0.02, 0.38]))
        else:
            weather = str(rng.choice(WEATHER_CONDITIONS, p=[0.60, 0.24, 0.10, 0.04, 0.02]))

        # Traffic level correlated with hour & destination congestion
        peak_hour = (8 <= dispatch_hour <= 11) or (17 <= dispatch_hour <= 21)
        cong_score = dest["congestion_base"] + (0.25 if peak_hour else 0.0) + float(rng.uniform(-0.1, 0.25))
        if cong_score < 0.25:
            traffic = "Low"
        elif cong_score < 0.45:
            traffic = "Moderate"
        elif cong_score < 0.65:
            traffic = "High"
        else:
            traffic = "Severe"

        # Warehouse processing time (hours) known at dispatch
        wh_proc_hrs = round(
            max(0.4, (1.2 if dest["tier"] == 1 else 2.2) + (0.9 if priority == "Economy" else -0.4) + float(rng.normal(0.5, 0.45))),
            2,
        )

        previous_attempts = int(rng.choice([0, 1, 2], p=[0.83, 0.13, 0.04]))

        # Compute realistic expected SLA duration (hours)
        base_speed = VEHICLE_TYPES[vehicle_type]["avg_speed_kmh"]
        sla_multiplier = {"Same-Day": 0.85, "Express": 0.95, "Standard": 1.15, "Economy": 1.35}[priority]
        expected_transit = (planned_distance_km / base_speed) * sla_multiplier + (wh_proc_hrs * 0.9)
        expected_duration_hrs = round(max(1.5, expected_transit + (4.0 if planned_distance_km > 300 else 0.8)), 2)

        # Compute actual duration with realistic delay drivers
        weather_penalty = {"Clear": 1.0, "Cloudy": 1.04, "Light Rain": 1.14, "Heavy Rain": 1.34, "Dense Fog": 1.38}[weather]
        traffic_penalty = {"Low": 0.95, "Moderate": 1.06, "High": 1.22, "Severe": 1.42}[traffic]
        tier_penalty = 1.0 if dest["tier"] == 1 else (1.12 if dest["tier"] == 2 else 1.28)
        attempt_penalty = previous_attempts * float(rng.uniform(2.5, 6.0))
        hotspot_penalty = float(rng.uniform(2.0, 7.5)) if (dest["code"] in hotspot_hubs and rng.random() < 0.45) else 0.0

        actual_route_km = round(planned_distance_km * float(rng.uniform(0.98, 1.18 if traffic in ("High", "Severe") else 1.06)), 2)

        raw_duration = (
            (actual_route_km / base_speed) * weather_penalty * traffic_penalty * tier_penalty
            + wh_proc_hrs
            + attempt_penalty
            + hotspot_penalty
            + float(rng.normal(0.6, max(0.6, planned_distance_km * 0.004)))
        )
        actual_duration_hrs = round(max(1.0, raw_duration), 2)

        is_delayed = int(actual_duration_hrs > expected_duration_hrs * 1.05)

        # Realistic delivery status / failures
        fail_prob = 0.02 + (0.06 if is_delayed else 0.0) + (0.05 if dest["code"] in hotspot_hubs else 0.0) + (0.08 * previous_attempts)
        if rng.random() < fail_prob:
            status = str(rng.choice(["Delivery Attempt Failed", "Returned to Origin"], p=[0.75, 0.25]))
        elif is_delayed:
            status = str(rng.choice(["Delivered", "Delayed"], p=[0.78, 0.22]))
        else:
            status = "Delivered"

        pickup_dt = dispatch_dt + timedelta(hours=wh_proc_hrs * 0.5)
        delivery_dt = dispatch_dt + timedelta(hours=actual_duration_hrs)

        records.append(
            {
                "shipment_id": f"SYN-SHP-{100000 + i}",
                "origin_hub": origin["code"],
                "origin_city": origin["city"],
                "origin_region": origin["region"],
                "origin_lat": origin_lat,
                "origin_lon": origin_lon,
                "destination_hub": dest["code"],
                "destination_city": dest["city"],
                "destination_region": dest["region"],
                "destination_lat": dest_lat,
                "destination_lon": dest_lon,
                "route_distance_km": planned_distance_km,
                "actual_route_km": actual_route_km,
                "weight_kg": weight_kg,
                "volume_cm3": volume_cm3,
                "priority": priority,
                "vehicle_type": vehicle_type,
                "warehouse_id": origin["code"],
                "delivery_agent_id": f"AGT-{int(rng.integers(1, 36)):03d}",
                "dispatch_timestamp": dispatch_dt.isoformat(),
                "pickup_timestamp": pickup_dt.isoformat(),
                "delivery_timestamp": delivery_dt.isoformat(),
                "warehouse_processing_hrs": wh_proc_hrs,
                "previous_attempts": previous_attempts,
                "weather_condition": weather,
                "traffic_level": traffic,
                "expected_duration_hrs": expected_duration_hrs,
                "actual_duration_hrs": actual_duration_hrs,
                "is_delayed": is_delayed,
                "delivery_status": status,
                "is_synthetic": True,
            }
        )

    df = pd.DataFrame(records)
    csv_path = out_path / "synthetic_logistics_shipments.csv"
    df.to_csv(csv_path, index=False)

    meta = {
        "dataset_name": "LogiSense Synthetic Logistics & Delivery Benchmark Dataset",
        "is_synthetic": True,
        "notice": "Clearly labeled synthetic benchmark dataset generated for development, testing, and ML training.",
        "row_count": len(df),
        "delay_rate": round(float(df["is_delayed"].mean()), 4),
        "failure_rate": round(float(df["delivery_status"].isin(["Delivery Attempt Failed", "Returned to Origin"]).mean()), 4),
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "columns": list(df.columns),
    }
    (out_path / "synthetic_dataset_metadata.json").write_text(json.dumps(meta, indent=2))
    return csv_path


if __name__ == "__main__":
    path = generate_synthetic_logistics_dataset()
    print(f"Generated synthetic benchmark dataset at: {path}")
