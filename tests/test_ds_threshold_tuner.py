from data_science.classification.threshold_tuner import find_optimal_f1_threshold


def test_find_optimal_f1_threshold():
    th, f1 = find_optimal_f1_threshold([0, 0, 1, 1], [0.1, 0.2, 0.6, 0.9])
    assert 0.25 <= th <= 0.6 and f1 == 1.0
