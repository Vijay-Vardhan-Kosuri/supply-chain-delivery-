from data_science.feature_engineering.distance_features import compute_circuity_ratio, great_circle_km


def test_distance_features():
    d = great_circle_km(28.6139, 77.2090, 19.0760, 72.8777)
    assert 1100 < d < 1200
    assert compute_circuity_ratio(1400.0, d) > 1.1
