"""Corridor-level SLA compliance and duration variance utilities."""

import pandas as pd


def compute_corridor_sla_summary(df: pd.DataFrame) -> list[dict]:
    if df.empty or not {"origin_city", "destination_city", "is_delayed"}.issubset(df.columns):
        return []
    grouped = df.groupby(["origin_city", "destination_city"])
    rows = []
    for (orig, dest), grp in grouped:
        delay_pct = round(float(grp["is_delayed"].mean() * 100.0), 2)
        rows.append(
            {
                "origin_city": str(orig),
                "destination_city": str(dest),
                "volume": int(len(grp)),
                "delay_rate_pct": delay_pct,
                "sla_compliance_pct": round(100.0 - delay_pct, 2),
            }
        )
    rows.sort(key=lambda r: r["sla_compliance_pct"])
    return rows
