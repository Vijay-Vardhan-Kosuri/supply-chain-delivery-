from django.conf import settings
from django.db import models
from apps.fleet.models import DeliveryAgent, Vehicle
from apps.shipments.models import Shipment


class DeliveryRecord(models.Model):
    shipment = models.OneToOneField(Shipment, on_delete=models.CASCADE, related_name="delivery_record")
    agent = models.ForeignKey(DeliveryAgent, on_delete=models.SET_NULL, null=True, blank=True, related_name="delivery_records")
    vehicle = models.ForeignKey(Vehicle, on_delete=models.SET_NULL, null=True, blank=True)
    scheduled_date = models.DateField(db_index=True)
    scheduled_window = models.CharField(max_length=64, default="09:00 - 18:00")
    attempt_count = models.PositiveIntegerField(default=1)
    delivery_outcome = models.CharField(max_length=40, default="Pending")
    pod_verified = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-scheduled_date", "-updated_at"]
        indexes = [
            models.Index(fields=["agent", "scheduled_date", "delivery_outcome"], name="idx_deliv_agent_dt_out"),
        ]
