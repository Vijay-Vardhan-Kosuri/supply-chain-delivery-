from apps.analytics.kpi_formulas import calculate_failure_rate_pct, calculate_on_time_rate_pct


def test_analytics_kpi_formulas():
    assert calculate_on_time_rate_pct(100, 15) == 85.0
    assert calculate_on_time_rate_pct(0, 0) == 0.0
    assert calculate_failure_rate_pct(200, 10) == 5.0
