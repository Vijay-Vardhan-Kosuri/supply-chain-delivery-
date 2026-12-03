import pytest
from apps.organizations.models import Region
from apps.shipments.models import Shipment
from tests.test_rbac_and_auth import auth_client


@pytest.mark.django_db
def test_shipment_creation_tracking_and_lifecycle():
    ops = auth_client("ops.manager@logisense.io", "LogiSense@Demo2026!")
    agent = auth_client("agent.one@logisense.io", "LogiSense@Demo2026!")
    cust = auth_client("customer@logisense.io", "LogiSense@Demo2026!")

    north = Region.objects.get(name="North")
    west = Region.objects.get(name="West")

    # Ops creates shipment
    res = ops.post(
        "/api/v1/shipments/",
        {
            "origin_region": north.id,
            "destination_region": west.id,
            "origin_city": "Delhi NCR",
            "destination_city": "Mumbai",
            "origin_lat": 28.6139,
            "origin_lon": 77.2090,
            "destination_lat": 19.0760,
            "destination_lon": 72.8777,
            "weight_kg": 12.5,
            "priority": "Express",
            "vehicle_type": "Cargo Van",
        },
        format="json",
    )
    assert res.status_code == 201
    shp_id = res.data["id"]
    tracking_id = res.data["tracking_id"]
    assert tracking_id.startswith("LGS-")

    # Customer cannot view Ops shipment that doesn't belong to them
    assert cust.get(f"/api/v1/shipments/track/{tracking_id}/").status_code == 404

    # Customer creates own shipment and can track it, but cannot update status
    cust_res = cust.post(
        "/api/v1/shipments/",
        {
            "origin_region": north.id,
            "destination_region": west.id,
            "origin_city": "Delhi NCR",
            "destination_city": "Pune",
            "origin_lat": 28.6139,
            "origin_lon": 77.2090,
            "destination_lat": 18.5204,
            "destination_lon": 73.8567,
            "weight_kg": 4.0,
            "priority": "Standard",
        },
        format="json",
    )
    assert cust_res.status_code == 201
    cust_tid = cust_res.data["tracking_id"]
    assert cust.get(f"/api/v1/shipments/track/{cust_tid}/").status_code == 200
    assert cust.post(f"/api/v1/shipments/{cust_res.data['id']}/update_status/", {"status": "Delivered"}, format="json").status_code == 403

    # Assign agent 1 to ops shipment & verify agent can mark Out for Delivery -> Delivered
    agents = ops.get("/api/v1/fleet/agents/").data
    agent_list = agents.get("results") or agents
    agt1 = next(a for a in agent_list if a["agent_code"] == "AGT-001")
    assign_res = ops.post(f"/api/v1/shipments/{shp_id}/assign/", {"agent_id": agt1["id"]}, format="json")
    assert assign_res.status_code == 200

    # Agent cannot set warehouse-only status like 'At Origin Hub'
    bad_st = agent.post(f"/api/v1/shipments/{shp_id}/update_status/", {"status": "At Origin Hub"}, format="json")
    assert bad_st.status_code == 403

    # Agent marks Delivered
    deliv_res = agent.post(
        f"/api/v1/shipments/{shp_id}/update_status/",
        {"status": "Delivered", "location_city": "Mumbai", "notes": "Signed by recipient"},
        format="json",
    )
    assert deliv_res.status_code == 200
    assert deliv_res.data["status"] == "Delivered"
    assert len(deliv_res.data["events"]) >= 3
