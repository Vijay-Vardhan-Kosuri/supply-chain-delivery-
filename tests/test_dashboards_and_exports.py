import pytest
from data_science.feature_engineering.features import (
    LEAKAGE_COLUMNS,
    PRE_DISPATCH_CATEGORICAL_FEATURES,
    PRE_DISPATCH_NUMERIC_FEATURES,
)
from tests.test_rbac_and_auth import auth_client


@pytest.mark.django_db
def test_all_seven_role_dashboards_and_exports():
    accounts = [
        ("superadmin@logisense.io", "LogiSense@Admin2026!"),
        ("ops.manager@logisense.io", "LogiSense@Demo2026!"),
        ("fleet.manager@logisense.io", "LogiSense@Demo2026!"),
        ("warehouse.manager@logisense.io", "LogiSense@Demo2026!"),
        ("agent.one@logisense.io", "LogiSense@Demo2026!"),
        ("data.analyst@logisense.io", "LogiSense@Demo2026!"),
        ("customer@logisense.io", "LogiSense@Demo2026!"),
    ]
    for email, pw in accounts:
        client = auth_client(email, pw)
        res = client.get("/api/v1/analytics/dashboard/")
        assert res.status_code == 200, f"Dashboard failed for {email}"
        assert "kpis" in res.data
        assert "status_distribution" in res.data

    # Test CSV, XLSX, and PDF exports for Operations Manager
    ops = auth_client("ops.manager@logisense.io", "LogiSense@Demo2026!")
    for fmt in ("csv", "xlsx", "pdf"):
        exp = ops.get(f"/api/v1/analytics/export/?export_format={fmt}")
        assert exp.status_code == 200
        assert len(exp.content) > 50


def test_ml_features_have_zero_target_leakage():
    all_features = set(PRE_DISPATCH_NUMERIC_FEATURES + PRE_DISPATCH_CATEGORICAL_FEATURES)
    assert all_features.isdisjoint(LEAKAGE_COLUMNS)
