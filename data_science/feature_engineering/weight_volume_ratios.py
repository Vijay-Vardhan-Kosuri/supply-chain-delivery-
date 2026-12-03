"""Volumetric weight and load density feature helpers."""

import math


def compute_volumetric_weight_kg(volume_cm3: float, divisor: float = 5000.0) -> float:
    if volume_cm3 <= 0 or divisor <= 0:
        return 0.0
    return round(volume_cm3 / divisor, 2)


def compute_log_weight(weight_kg: float) -> float:
    return round(math.log1p(max(0.0, float(weight_kg))), 4)
