"""
Dataset Validation, Profiling, Cleaning & Preprocessing Pipeline.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from data_science.feature_engineering.features import (
    PRE_DISPATCH_CATEGORICAL_FEATURES,
    PRE_DISPATCH_NUMERIC_FEATURES,
)

REQUIRED_LOGISTICS_COLUMNS = [
    "shipment_id",
    "origin_lat",
    "origin_lon",
    "destination_lat",
    "destination_lon",
    "route_distance_km",
    "weight_kg",
    "priority",
    "vehicle_type",
    "dispatch_timestamp",
]


def validate_and_profile_dataset(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Validate uploaded/loaded logistics dataframe and compute a comprehensive
    data quality report (missing values, duplicates, types, IQR outliers).
    """
    missing_cols = [c for c in REQUIRED_LOGISTICS_COLUMNS if c not in df.columns]
    row_count = int(len(df))
    col_count = int(len(df.columns))

    missing_summary = {
        str(col): {
            "count": int(df[col].isna().sum()),
            "percentage": round(float(df[col].isna().mean() * 100), 2) if row_count else 0.0,
        }
        for col in df.columns
    }

    duplicate_rows = int(df.duplicated().sum())
    duplicate_ids = int(df["shipment_id"].duplicated().sum()) if "shipment_id" in df.columns else 0

    outliers: Dict[str, Dict[str, Any]] = {}
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    for col in numeric_cols[:12]:
        series = df[col].dropna()
        if len(series) < 4:
            continue
        q1 = float(series.quantile(0.25))
        q3 = float(series.quantile(0.75))
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        outlier_count = int(((series < lower) | (series > upper)).sum())
        outliers[str(col)] = {
            "q1": round(q1, 3),
            "q3": round(q3, 3),
            "lower_bound": round(lower, 3),
            "upper_bound": round(upper, 3),
            "outlier_count": outlier_count,
            "min": round(float(series.min()), 3),
            "max": round(float(series.max()), 3),
            "mean": round(float(series.mean()), 3),
            "std": round(float(series.std(ddof=1)) if len(series) > 1 else 0.0, 3),
        }

    dtypes = {str(col): str(dtype) for col, dtype in df.dtypes.items()}

    is_valid = len(missing_cols) == 0 and row_count >= 10
    errors: List[str] = []
    if missing_cols:
        errors.append(f"Missing required columns: {', '.join(missing_cols)}")
    if row_count < 10:
        errors.append("Dataset must contain at least 10 rows for analysis.")

    total_cells = max(1, row_count * col_count)
    total_missing = sum(v["count"] for v in missing_summary.values())
    quality_score = round(
        max(0.0, 100.0 - (total_missing / total_cells) * 100.0 - (duplicate_rows / max(1, row_count)) * 20.0),
        2,
    )

    return {
        "is_valid": is_valid,
        "errors": errors,
        "row_count": row_count,
        "column_count": col_count,
        "columns": [str(c) for c in df.columns],
        "dtypes": dtypes,
        "missing_summary": missing_summary,
        "duplicate_rows": duplicate_rows,
        "duplicate_shipment_ids": duplicate_ids,
        "outliers": outliers,
        "quality_score": quality_score,
    }


def clean_logistics_dataset(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Clean raw logistics dataset: deduplicate, coerce numeric types, clip invalid negatives,
    and impute missing categorical/numeric fields safely.
    """
    initial_rows = len(df)
    cleaned = df.copy()

    if "shipment_id" in cleaned.columns:
        cleaned = cleaned.drop_duplicates(subset=["shipment_id"], keep="first")
    else:
        cleaned = cleaned.drop_duplicates()

    deduped_rows = initial_rows - len(cleaned)

    for col in ["route_distance_km", "weight_kg", "actual_duration_hrs", "expected_duration_hrs"]:
        if col in cleaned.columns:
            cleaned[col] = pd.to_numeric(cleaned[col], errors="coerce")
            cleaned.loc[cleaned[col] <= 0, col] = np.nan
            if cleaned[col].isna().any():
                cleaned[col] = cleaned[col].fillna(cleaned[col].median())

    for col in ["origin_lat", "origin_lon", "destination_lat", "destination_lon"]:
        if col in cleaned.columns:
            cleaned[col] = pd.to_numeric(cleaned[col], errors="coerce")

    cleaned = cleaned.dropna(subset=[c for c in ["origin_lat", "origin_lon", "destination_lat", "destination_lon"] if c in cleaned.columns])

    report = {
        "initial_rows": initial_rows,
        "final_rows": len(cleaned),
        "duplicates_removed": deduped_rows,
        "invalid_geo_rows_removed": (initial_rows - deduped_rows) - len(cleaned),
    }
    return cleaned.reset_index(drop=True), report


def build_feature_preprocessor(
    numeric_features: List[str] | None = None,
    categorical_features: List[str] | None = None,
) -> ColumnTransformer:
    """
    Build scikit-learn ColumnTransformer with median imputation + standard scaling
    for numeric features and most-frequent imputation + OneHotEncoder for categoricals.
    """
    num_cols = numeric_features or PRE_DISPATCH_NUMERIC_FEATURES
    cat_cols = categorical_features or PRE_DISPATCH_CATEGORICAL_FEATURES

    num_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    cat_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )

    return ColumnTransformer(
        transformers=[
            ("num", num_pipeline, num_cols),
            ("cat", cat_pipeline, cat_cols),
        ],
        remainder="drop",
    )
