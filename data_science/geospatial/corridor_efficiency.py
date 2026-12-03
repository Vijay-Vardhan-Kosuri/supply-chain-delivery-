"""Documented corridor efficiency score formula."""


def compute_corridor_efficiency(delay_rate_pct: float, detour_pct: float, success_rate_pct: float) -> float:
    raw = 100.0 - (0.45 * delay_rate_pct) - (1.8 * max(0.0, detour_pct)) - (0.3 * (100.0 - success_rate_pct))
    return round(max(0.0, min(100.0, raw)), 2)
