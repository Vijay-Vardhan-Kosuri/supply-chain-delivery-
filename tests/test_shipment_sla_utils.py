from apps.shipments.sla_utils import evaluate_sla_breach


def test_evaluate_sla_breach_tiers():
    assert evaluate_sla_breach(20.0, 20.5)["is_delayed"] is False
    mod = evaluate_sla_breach(20.0, 23.0)
    assert mod["is_delayed"] is True and mod["status"] == "MODERATE_DELAY"
    sev = evaluate_sla_breach(20.0, 30.0)
    assert sev["status"] == "SEVERE_DELAY" and sev["breach_hrs"] == 10.0
