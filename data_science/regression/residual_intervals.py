"""Empirical residual quantile interval calibration for regression models."""

import numpy as np


def compute_empirical_interval_bounds(y_true, y_pred, q_low: float = 0.10, q_high: float = 0.90) -> dict:
    residuals = np.asarray(y_true, dtype=float) - np.asarray(y_pred, dtype=float)
    return {
        "q_low_hrs": round(float(np.quantile(residuals, q_low)), 3),
        "q_high_hrs": round(float(np.quantile(residuals, q_high)), 3),
    }


def apply_interval(prediction_hrs: float, q_low_hrs: float, q_high_hrs: float) -> tuple[float, float]:
    lower = max(0.5, round(prediction_hrs + q_low_hrs, 2))
    upper = max(prediction_hrs + 0.5, round(prediction_hrs + q_high_hrs, 2))
    return lower, upper
