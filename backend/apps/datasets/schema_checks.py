"""Dataset filename security check and column completeness helper."""

from pathlib import Path

SAFE_DATASET_EXTENSIONS = {".csv", ".xlsx", ".xls"}


def is_allowed_dataset_file(filename: str) -> bool:
    return Path(filename or "").suffix.lower() in SAFE_DATASET_EXTENSIONS


def compute_completeness_pct(row_count: int, col_count: int, total_missing: int) -> float:
    total_cells = max(1, row_count * col_count)
    return round(max(0.0, (1.0 - (total_missing / total_cells)) * 100.0), 2)
