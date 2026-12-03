"""Audit log aggregation helpers for compliance summaries."""

from django.db.models import Count
from .models import AuditLog


def summarize_audit_activity() -> dict:
    by_action = list(AuditLog.objects.values("action").annotate(count=Count("id")).order_by("-count"))
    by_resource = list(AuditLog.objects.values("resource_type").annotate(count=Count("id")).order_by("-count"))
    return {
        "total_events": AuditLog.objects.count(),
        "by_action": by_action,
        "by_resource": by_resource,
    }
