"""Daily shipment trend bucket normalizer."""


def normalize_trend_entry(day_obj, total: int, delivered: int, delayed: int) -> dict:
    return {
        "date": day_obj.isoformat() if day_obj else "",
        "total": int(total or 0),
        "delivered": int(delivered or 0),
        "delayed": int(delayed or 0),
    }
