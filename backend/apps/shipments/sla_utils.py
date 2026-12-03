"""Shipment SLA breach evaluation and delay severity helpers."""


def evaluate_sla_breach(expected_hrs: float, actual_hrs: float, grace_ratio: float = 1.05) -> dict:
    if expected_hrs <= 0 or actual_hrs is None:
        return {"status": "PENDING", "breach_hrs": 0.0, "is_delayed": False}
    threshold = expected_hrs * grace_ratio
    breach = round(actual_hrs - expected_hrs, 2)
    is_delayed = actual_hrs > threshold
    if not is_delayed:
        severity = "ON_TIME"
    elif breach >= 8.0:
        severity = "SEVERE_DELAY"
    else:
        severity = "MODERATE_DELAY"
    return {"status": severity, "breach_hrs": max(0.0, breach), "is_delayed": is_delayed}
