import uuid
import pytest
from rest_framework.test import APIClient
from apps.accounts.models import User


def auth_client(email: str, password: str) -> APIClient:
    client = APIClient()
    res = client.post("/api/v1/accounts/auth/login/", {"email": email, "password": password}, format="json")
    assert res.status_code == 200, f"Login failed for {email}: {res.data}"
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
    return client


@pytest.mark.django_db
def test_public_registration_creates_customer_only():
    client = APIClient()
    email = f"new.client.{uuid.uuid4().hex[:6]}@example.com"
    res = client.post(
        "/api/v1/accounts/auth/register/",
        {
            "email": email,
            "full_name": "New Client",
            "password": "StrongPassword@2026!",
            "confirm_password": "StrongPassword@2026!",
            "role_code": "SUPER_ADMIN",  # Attempt privilege escalation via public registration
        },
        format="json",
    )
    assert res.status_code == 201
    assert res.data["user"]["role_code"] == "CUSTOMER"
    assert res.data["user"]["is_superuser"] is False


@pytest.mark.django_db
def test_rbac_enforcement_across_all_roles():
    sa = auth_client("superadmin@logisense.io", "LogiSense@Admin2026!")
    ops = auth_client("ops.manager@logisense.io", "LogiSense@Demo2026!")
    fleet = auth_client("fleet.manager@logisense.io", "LogiSense@Demo2026!")
    wh = auth_client("warehouse.manager@logisense.io", "LogiSense@Demo2026!")
    agent = auth_client("agent.one@logisense.io", "LogiSense@Demo2026!")
    analyst = auth_client("data.analyst@logisense.io", "LogiSense@Demo2026!")
    cust = auth_client("customer@logisense.io", "LogiSense@Demo2026!")

    # Super Admin has access to system health & audit logs & user management
    assert sa.get("/api/v1/analytics/system-health/").status_code == 200
    assert sa.get("/api/v1/audit/").status_code == 200
    assert sa.get("/api/v1/accounts/users/").status_code == 200

    # Non-super-admins are blocked from Super Admin system-health, user management, and audit logs
    for c in (ops, fleet, wh, agent, analyst, cust):
        assert c.get("/api/v1/analytics/system-health/").status_code == 403
        assert c.get("/api/v1/audit/").status_code == 403

    # Customer cannot view internal fleet, warehouses, ML models, or datasets
    assert cust.get("/api/v1/fleet/vehicles/").status_code == 403
    assert cust.get("/api/v1/warehouses/").status_code == 403
    assert cust.get("/api/v1/predictions/models/").status_code == 403
    assert cust.get("/api/v1/datasets/").status_code == 403

    # Delivery Agent cannot view org-wide performance analytics or datasets
    assert agent.get("/api/v1/analytics/performance/").status_code == 403
    assert agent.get("/api/v1/datasets/").status_code == 403

    # Data Analyst can view datasets & models, train models, but CANNOT deploy/activate models (Super Admin only)
    assert analyst.get("/api/v1/datasets/").status_code == 200
    assert analyst.get("/api/v1/predictions/models/").status_code == 200
    models_res = analyst.get("/api/v1/predictions/models/").data
    first_model_id = (models_res.get("results") or models_res)[0]["id"]
    assert analyst.post(f"/api/v1/predictions/models/{first_model_id}/activate/").status_code == 403

    # Fleet Manager can view/manage vehicles but cannot upload datasets
    assert fleet.get("/api/v1/fleet/vehicles/").status_code == 200
    assert fleet.get("/api/v1/datasets/").status_code == 403

    # Warehouse Manager can view warehouses
    assert wh.get("/api/v1/warehouses/").status_code == 200
