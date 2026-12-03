import pandas as pd
from data_science.datasets.benchmark_stats import compute_benchmark_summary


def test_compute_benchmark_summary():
    df = pd.DataFrame([{"is_delayed": 1, "route_distance_km": 100.0}, {"is_delayed": 0, "route_distance_km": 200.0}])
    res = compute_benchmark_summary(df)
    assert res["rows"] == 2 and res["delay_rate"] == 0.5 and res["avg_distance_km"] == 150.0
