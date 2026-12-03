"""Notification and operational alert digest helpers."""

from django.db.models import Count
from .models import Notification, OperationalAlert


def get_alert_severity_summary() -> dict:
    open_qs = OperationalAlert.objects.exclude(status="RESOLVED")
    counts = {row["severity"]: row["count"] for row in open_qs.values("severity").annotate(count=Count("id"))}
    return {
        "total_open_alerts": open_qs.count(),
        "by_severity": counts,
    }


def get_unread_notification_count(user) -> int:
    return Notification.objects.filter(user=user, is_read=False).count()
