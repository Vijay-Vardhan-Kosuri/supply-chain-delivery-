from data_science.regression.residual_intervals import apply_interval, compute_empirical_interval_bounds


def test_residual_interval_calibration():
    bounds = compute_empirical_interval_bounds([10, 12, 14, 16, 18], [11, 11, 14, 15, 20])
    lo, hi = apply_interval(15.0, bounds["q_low_hrs"], bounds["q_high_hrs"])
    assert lo <= 15.0 <= hi
