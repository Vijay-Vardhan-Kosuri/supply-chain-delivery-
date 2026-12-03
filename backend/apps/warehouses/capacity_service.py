"""Warehouse hub bottleneck and headroom calculation helpers."""


def assess_hub_bottleneck(
    utilization_pct: float,
    avg_processing_hrs: float,
    max_util_pct: float = 85.0,
    max_proc_hrs: float = 3.0,
) -> dict:
    over_capacity = utilization_pct >= max_util_pct
    slow_processing = avg_processing_hrs >= max_proc_hrs
    return {
        "bottleneck": over_capacity or slow_processing,
        "over_capacity": over_capacity,
        "slow_processing": slow_processing,
        "headroom_pct": round(max(0.0, 100.0 - utilization_pct), 2),
    }
