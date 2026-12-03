from types import SimpleNamespace
from apps.predictions.feature_mapper import shipment_to_prediction_payload


def test_shipment_to_prediction_payload():
    dummy = SimpleNamespace(
        origin_lat=28.6, origin_lon=77.2, destination_lat=19.0, destination_lon=72.8,
        route_distance_km=1400.0, weight_kg=10.0, priority="Express", vehicle_type="Light Truck",
        origin_region=SimpleNamespace(name="North"), destination_region=SimpleNamespace(name="West"),
        weather_condition="Clear", traffic_level="Low", warehouse_processing_hrs=1.2,
        previous_attempts=0, expected_duration_hrs=26.0,
    )
    payload = shipment_to_prediction_payload(dummy)
    assert payload["origin_region"] == "North" and payload["destination_region"] == "West"
