"""Dataset version filename & tag helper."""

import re


def build_cleaned_filename(dataset_id: int, version_number: int, original_name: str) -> str:
    safe = re.sub(r"[^a-zA-Z0-9_.-]", "_", original_name or "dataset.csv")[:80]
    return f"dataset_{dataset_id}_v{version_number}_cleaned_{safe}"
