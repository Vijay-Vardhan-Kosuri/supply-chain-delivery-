"""Safe JSON serialization sanitizer for dataset preview rows."""

import pandas as pd


def sanitize_preview_dataframe(df: pd.DataFrame, limit: int = 25) -> list[dict]:
    bounded = max(1, min(100, int(limit)))
    return df.head(bounded).fillna("").to_dict(orient="records")
