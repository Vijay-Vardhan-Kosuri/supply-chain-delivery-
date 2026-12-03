import io
import pytest
from tests.test_rbac_and_auth import auth_client


@pytest.mark.django_db
def test_ml_prediction_apis_and_dataset_upload():
    analyst = auth_client("data.analyst@logisense.io", "LogiSense@Demo2026!")

    # 1. Regression Delivery Time Prediction
    time_res = analyst.post(
        "/api/v1/predictions/predict-time/",
        {
            "origin_region": "North",
            "destination_region": "East",
            "origin_lat": 28.6139,
            "origin_lon": 77.2090,
            "destination_lat": 22.5726,
            "destination_lon": 88.3639,
            "weight_kg": 45.0,
            "priority": "Express",
            "vehicle_type": "Light Truck",
            "weather_condition": "Heavy Rain",
            "traffic_level": "High",
            "warehouse_processing_hrs": 2.0,
        },
        format="json",
    )
    assert time_res.status_code == 200
    assert time_res.data["predicted_duration_hrs"] > 0
    assert time_res.data["uncertainty_lower_hrs"] <= time_res.data["predicted_duration_hrs"]
    assert time_res.data["uncertainty_upper_hrs"] >= time_res.data["predicted_duration_hrs"]

    # 2. Classification Delay Risk Prediction
    delay_res = analyst.post(
        "/api/v1/predictions/predict-delay/",
        {
            "origin_region": "North",
            "destination_region": "East",
            "origin_lat": 28.6139,
            "origin_lon": 77.2090,
            "destination_lat": 25.5941,
            "destination_lon": 85.1376,
            "weight_kg": 120.0,
            "priority": "Economy",
            "vehicle_type": "Heavy Linehaul",
            "weather_condition": "Dense Fog",
            "traffic_level": "Severe",
            "warehouse_processing_hrs": 3.5,
            "previous_attempts": 1,
        },
        format="json",
    )
    assert delay_res.status_code == 200
    assert 0.0 <= delay_res.data["delay_probability"] <= 1.0
    assert delay_res.data["risk_category"] in ("Low Risk", "Medium Risk", "High Risk")

    # 3. High-Risk Zones & Route Intelligence
    zones_res = analyst.get("/api/v1/analytics/high-risk-zones/")
    assert zones_res.status_code == 200
    assert len(zones_res.data["zones"]) > 0

    route_res = analyst.get("/api/v1/routes/intelligence/")
    assert route_res.status_code == 200
    assert route_res.data["total_corridors_analyzed"] > 0

    # 4. Reject invalid non-CSV/non-Excel upload
    bad_file = io.BytesIO(b"print('malicious')")
    bad_file.name = "exploit.py"
    up_bad = analyst.post("/api/v1/datasets/", {"file": bad_file, "name": "Bad File"}, format="multipart")
    assert up_bad.status_code == 400
