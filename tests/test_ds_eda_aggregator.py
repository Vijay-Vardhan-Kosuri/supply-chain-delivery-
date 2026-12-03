import pandas as pd
from data_science.evaluation.eda_aggregator import group_delay_stats


def test_group_delay_stats():
    df = pd.DataFrame([
        {"priority": "Express", "is_delayed": 0},
        {"priority": "Express", "is_delayed": 1},
        {"priority": "Standard", "is_delayed": 0},
    ])
    res = {r["category"]: r for r in group_delay_stats(df, "priority")}
    assert res["Express"]["delay_rate_pct"] == 50.0
    assert res["Standard"]["count"] == 1
