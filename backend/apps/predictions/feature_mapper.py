"""Maps Shipment ORM instances into leakage-free prediction payloads."""


def shipment_to_prediction_payload(shipment) -> dict:
    return {
        "origin_lat": shipment.origin_lat,
        "origin_lon": shipment.origin_lon,
        "destination_lat": shipment.destination_lat,
        "destination_lon": shipment.destination_lon,
        "route_distance_km": shipment.route_distance_km,
        "weight_kg": shipment.weight_kg,
        "priority": shipment.priority,
        "vehicle_type": shipment.vehicle_type,
        "origin_region": shipment.origin_region.name,
        "destination_region": shipment.destination_region.name,
        "weather_condition": shipment.weather_condition,
        "traffic_level": shipment.traffic_level,
        "warehouse_processing_hrs": shipment.warehouse_processing_hrs,
        "previous_attempts": shipment.previous_attempts,
        "expected_duration_hrs": shipment.expected_duration_hrs,
    }
