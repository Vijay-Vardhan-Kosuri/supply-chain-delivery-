"""IQR-based numerical outlier detection helper."""

import pandas as pd


def detect_iqr_outliers(series: pd.Series) -> dict:
    clean = pd.to_numeric(series, errors="coerce").dropna()
    if len(clean) < 4:
        return {"outlier_count": 0, "lower_bound": None, "upper_bound": None}
    q1 = float(clean.quantile(0.25))
    q3 = float(clean.quantile(0.75))
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    count = int(((clean < lower) | (clean > upper)).sum())
    return {"outlier_count": count, "lower_bound": round(lower, 3), "upper_bound": round(upper, 3)}
