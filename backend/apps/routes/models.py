from django.db import models
from apps.fleet.models import DeliveryAgent, Vehicle
from apps.organizations.models import Region
from apps.shipments.models import Shipment


class DeliveryRoute(models.Model):
    STATUS_CHOICES = [
        ("PLANNED", "Planned"),
        ("ACTIVE", "Active"),
        ("COMPLETED", "Completed"),
        ("DISRUPTED", "Disrupted"),
    ]

    route_code = models.CharField(max_length=40, unique=True, db_index=True)
    name = models.CharField(max_length=150)
    origin_region = models.ForeignKey(Region, on_delete=models.PROTECT, related_name="origin_routes")
    destination_region = models.ForeignKey(Region, on_delete=models.PROTECT, related_name="destination_routes")
    origin_city = models.CharField(max_length=80)
    destination_city = models.CharField(max_length=80)
    origin_lat = models.FloatField()
    origin_lon = models.FloatField()
    destination_lat = models.FloatField()
    destination_lon = models.FloatField()
    planned_distance_km = models.FloatField()
    actual_distance_km = models.FloatField(null=True, blank=True)
    estimated_duration_hrs = models.FloatField()
    assigned_vehicle = models.ForeignKey(Vehicle, on_delete=models.SET_NULL, null=True, blank=True, related_name="routes")
    assigned_agent = models.ForeignKey(DeliveryAgent, on_delete=models.SET_NULL, null=True, blank=True, related_name="routes")
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default="PLANNED")
    delay_frequency_pct = models.FloatField(default=0.0)
    success_rate_pct = models.FloatField(default=100.0)
    route_geometry = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "origin_region", "destination_region"], name="idx_route_st_orig_dest"),
        ]

    def __str__(self):
        return f"{self.route_code}: {self.origin_city} -> {self.destination_city}"


class RouteStop(models.Model):
    route = models.ForeignKey(DeliveryRoute, on_delete=models.CASCADE, related_name="stops")
    shipment = models.ForeignKey(Shipment, on_delete=models.SET_NULL, null=True, blank=True, related_name="route_stops")
    sequence_order = models.PositiveIntegerField()
    stop_name = models.CharField(max_length=120)
    city = models.CharField(max_length=80)
    latitude = models.FloatField()
    longitude = models.FloatField()
    eta = models.DateTimeField(null=True, blank=True)
    completed = models.BooleanField(default=False)

    class Meta:
        ordering = ["sequence_order"]
