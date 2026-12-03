import pytest
from data_science.preprocessing.leakage_guard import assert_no_leakage_columns


def test_leakage_guard_blocks_post_delivery_fields():
    assert_no_leakage_columns(["route_distance_km", "weight_kg", "priority"])
    with pytest.raises(ValueError):
        assert_no_leakage_columns(["route_distance_km", "actual_duration_hrs"])
