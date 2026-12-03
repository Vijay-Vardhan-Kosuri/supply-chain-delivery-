"""Corridor detour ratio and stop sequence integrity checks."""


def validate_stop_sequence(orders: list[int]) -> bool:
    if not orders:
        return True
    sorted_orders = sorted(orders)
    return sorted_orders == list(range(1, len(orders) + 1))


def compute_detour_overhead_pct(planned_km: float, actual_km: float) -> float:
    if planned_km <= 0:
        return 0.0
    return round(((actual_km - planned_km) / planned_km) * 100.0, 2)
