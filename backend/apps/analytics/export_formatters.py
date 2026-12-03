"""Structured row formatter for CSV, Excel, and PDF shipment reports."""


def format_shipment_export_row(s) -> dict:
    return {
        "Tracking ID": s.tracking_id,
        "Origin City": s.origin_city,
        "Destination City": s.destination_city,
        "Region": s.destination_region.name,
        "Priority": s.priority,
        "Vehicle Type": s.vehicle_type,
        "Weight (kg)": s.weight_kg,
        "Distance (km)": s.route_distance_km,
        "Status": s.status,
        "Delayed": "Yes" if s.is_delayed else "No",
    }
