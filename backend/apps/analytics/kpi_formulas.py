"""Documented operational KPI calculation helpers."""


def calculate_on_time_rate_pct(delivered_count: int, delayed_among_delivered: int) -> float:
    if delivered_count <= 0:
        return 0.0
    on_time = max(0, delivered_count - delayed_among_delivered)
    return round((on_time / delivered_count) * 100.0, 2)


def calculate_failure_rate_pct(total_shipments: int, failed_shipments: int) -> float:
    if total_shipments <= 0:
        return 0.0
    return round((failed_shipments / total_shipments) * 100.0, 2)
