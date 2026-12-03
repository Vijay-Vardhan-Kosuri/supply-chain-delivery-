"""Calibration threshold sanity checks for prediction risk tiers."""


def validate_risk_threshold_bounds(low_max: float, high_min: float) -> bool:
    return 0.0 < float(low_max) < float(high_min) < 1.0


def validate_prediction_interval(lower_hrs: float, pred_hrs: float, upper_hrs: float) -> bool:
    return 0.0 <= float(lower_hrs) <= float(pred_hrs) <= float(upper_hrs)
