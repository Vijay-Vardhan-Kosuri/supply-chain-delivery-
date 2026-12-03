"""Runtime data-leakage assertion utilities for ML training and inference."""

from typing import Iterable
from data_science.feature_engineering.features import LEAKAGE_COLUMNS


def assert_no_leakage_columns(feature_names: Iterable[str]) -> None:
    overlap = sorted(set(feature_names).intersection(LEAKAGE_COLUMNS))
    if overlap:
        raise ValueError(f"Target leakage detected in feature list: {', '.join(overlap)}")
