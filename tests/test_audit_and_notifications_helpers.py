import pytest
from apps.audit.reporting import summarize_audit_activity
from apps.notifications.digest import get_alert_severity_summary


@pytest.mark.django_db
def test_audit_and_alert_summary_helpers():
    audit_sum = summarize_audit_activity()
    assert "total_events" in audit_sum
    alert_sum = get_alert_severity_summary()
    assert "total_open_alerts" in alert_sum
