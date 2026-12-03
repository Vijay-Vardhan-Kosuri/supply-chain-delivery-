"""Missing value diagnostic profiler for logistics CSV/Excel uploads."""

import pandas as pd


def profile_missing_values(df: pd.DataFrame) -> dict:
    total = max(1, len(df))
    return {
        str(col): {
            "missing_count": int(df[col].isna().sum()),
            "missing_pct": round(float(df[col].isna().sum() / total * 100.0), 2),
        }
        for col in df.columns
    }
