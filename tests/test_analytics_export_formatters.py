from types import SimpleNamespace
from apps.analytics.export_formatters import format_shipment_export_row


def test_format_shipment_export_row():
    s = SimpleNamespace(
        tracking_id="LGS-1", origin_city="Delhi", destination_city="Mumbai",
        destination_region=SimpleNamespace(name="West"), priority="Express",
        vehicle_type="Cargo Van", weight_kg=12.0, route_distance_km=1400.0,
        status="Delivered", is_delayed=False,
    )
    row = format_shipment_export_row(s)
    assert row["Tracking ID"] == "LGS-1" and row["Delayed"] == "No"
