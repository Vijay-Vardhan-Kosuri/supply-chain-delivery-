"""Exploratory Data Analysis (EDA) grouping helper."""

import pandas as pd


def group_delay_stats(df: pd.DataFrame, column: str) -> list[dict]:
    if df.empty or column not in df.columns:
        return []
    out = []
    for key, grp in df.groupby(column):
        out.append(
            {
                "category": str(key),
                "count": int(len(grp)),
                "delay_rate_pct": round(float(grp["is_delayed"].mean() * 100.0), 2) if "is_delayed" in grp.columns else 0.0,
            }
        )
    return out
