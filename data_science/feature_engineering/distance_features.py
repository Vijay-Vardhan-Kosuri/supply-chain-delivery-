"""Circuity ratio and inter-city distance feature helpers."""

import math


def compute_circuity_ratio(planned_km: float, straight_line_km: float) -> float:
    if straight_line_km <= 0:
        return 1.24
    return round(max(1.0, planned_km / straight_line_km), 3)


def great_circle_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)
