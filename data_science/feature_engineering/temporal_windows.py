"""Temporal dispatch window and seasonal risk indicator helpers."""


def classify_dispatch_window(hour: int) -> str:
    if 8 <= hour <= 11:
        return "MORNING_PEAK"
    if 17 <= hour <= 21:
        return "EVENING_PEAK"
    if 22 <= hour or hour <= 5:
        return "NIGHT_LINEHAUL"
    return "OFF_PEAK_DAY"


def is_monsoon_or_fog_month(month: int) -> bool:
    return month in (6, 7, 8, 9, 12, 1, 2)
