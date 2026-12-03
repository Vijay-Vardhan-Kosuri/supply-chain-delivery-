from django.conf import settings
from django.db import models
from apps.organizations.models import Region
from apps.shipments.models import Shipment


class Notification(models.Model):
    CATEGORIES = [
        ("SHIPMENT", "Shipment Update"),
        ("ASSIGNMENT", "Assignment"),
        ("DELAY_ALERT", "Delay Alert"),
        ("SYSTEM", "System"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=160)
    message = models.TextField()
    category = models.CharField(max_length=24, choices=CATEGORIES, default="SHIPMENT")
    related_tracking_id = models.CharField(max_length=40, blank=True, default="")
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "is_read", "-created_at"], name="idx_notif_user_read_dt"),
        ]


class OperationalAlert(models.Model):
    ALERT_TYPES = [
        ("PREDICTED_DELAY", "Predicted Delay"),
        ("ACTUAL_DELAY", "Actual Delay"),
        ("DELIVERY_FAILURE", "Delivery Attempt Failed"),
        ("HIGH_RISK_ZONE", "High-Risk Zone"),
        ("WAREHOUSE_BOTTLENECK", "Warehouse Bottleneck"),
        ("ROUTE_DISRUPTION", "Route Disruption"),
        ("CUSTOMER_COMPLAINT", "Customer Complaint"),
    ]
    SEVERITY_CHOICES = [("LOW", "Low"), ("MEDIUM", "Medium"), ("HIGH", "High"), ("CRITICAL", "Critical")]
    STATUS_CHOICES = [("OPEN", "Open"), ("ACKNOWLEDGED", "Acknowledged"), ("RESOLVED", "Resolved")]

    alert_type = models.CharField(max_length=32, choices=ALERT_TYPES, db_index=True)
    severity = models.CharField(max_length=16, choices=SEVERITY_CHOICES, default="MEDIUM")
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="OPEN", db_index=True)
    title = models.CharField(max_length=180)
    message = models.TextField()
    shipment = models.ForeignKey(Shipment, on_delete=models.SET_NULL, null=True, blank=True, related_name="alerts")
    region = models.ForeignKey(Region, on_delete=models.SET_NULL, null=True, blank=True, related_name="alerts")
    acknowledged_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="acknowledged_alerts")
    resolved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="resolved_alerts")
    resolution_notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
