"""Documented geospatial zone risk score and tier classification."""


def compute_zone_risk_score(delay_rate: float, failure_rate: float, normalized_volume: float) -> tuple[float, str]:
    score = round(100.0 * (0.50 * delay_rate + 0.35 * failure_rate + 0.15 * normalized_volume), 2)
    if score >= 34.0:
        tier = "High Risk"
    elif score >= 21.0:
        tier = "Medium Risk"
    else:
        tier = "Low Risk"
    return score, tier
