from apps.organizations.geo_utils import is_valid_coordinate
from apps.routes.corridor_validator import compute_detour_overhead_pct, validate_stop_sequence


def test_route_and_geo_helpers():
    assert is_valid_coordinate(28.6139, 77.2090) is True
    assert is_valid_coordinate(95.0, 77.2) is False
    assert validate_stop_sequence([1, 2, 3]) is True
    assert validate_stop_sequence([1, 3]) is False
    assert compute_detour_overhead_pct(100.0, 112.5) == 12.5
