"""Safe shipment record deduplicator."""

import pandas as pd


def deduplicate_shipments(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    before = len(df)
    if "shipment_id" in df.columns:
        out = df.drop_duplicates(subset=["shipment_id"], keep="first")
    else:
        out = df.drop_duplicates(keep="first")
    return out.reset_index(drop=True), before - len(out)
