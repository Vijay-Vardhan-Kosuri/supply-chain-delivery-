from apps.fleet.cost_estimator import estimate_trip_fuel_cost


def test_estimate_trip_fuel_cost():
    res = estimate_trip_fuel_cost(140.0, 14.0, 100.0)
    assert res["fuel_liters"] == 10.0
    assert res["estimated_cost"] == 1000.0
    assert estimate_trip_fuel_cost(0.0, 14.0)["estimated_cost"] == 0.0
