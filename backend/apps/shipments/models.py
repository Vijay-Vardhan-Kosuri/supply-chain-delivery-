import uuid
from django.conf import settings
from django.db import models

from apps.fleet.models import DeliveryAgent, Vehicle
from apps.organizations.models import Region
from apps.warehouses.models import Warehouse


class CustomerProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="customer_profile")
    company_name = models.CharField(max_length=150, blank=True, default="")
    default_city = models.CharField(max_length=80, default="Delhi NCR")
    default_address = models.TextField(blank=True, default="")
    gst_number = models.CharField(max_length=32, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Customer: {self.user.full_name}"


class Shipment(models.Model):
    STATUS_CHOICES = [
        ("Shipment Created", "Shipment Created"),
        ("Pickup Scheduled", "Pickup Scheduled"),
        ("Picked Up", "Picked Up"),
        ("At Origin Hub", "At Origin Hub"),
        ("In Transit", "In Transit"),
        ("At Destination Hub", "At Destination Hub"),
        ("Out for Delivery", "Out for Delivery"),
        ("Delivered", "Delivered"),
        ("Delivery Attempt Failed", "Delivery Attempt Failed"),
        ("Delayed", "Delayed"),
        ("Returned to Origin", "Returned to Origin"),
    ]

    PRIORITY_CHOICES = [
        ("Standard", "Standard"),
        ("Express", "Express"),
        ("Same-Day", "Same-Day"),
        ("Economy", "Economy"),
    ]

    tracking_id = models.CharField(max_length=40, unique=True, db_index=True)
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="customer_shipments",
    )
    origin_warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="origin_shipments",
    )
    destination_warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="destination_shipments",
    )
    origin_region = models.ForeignKey(Region, on_delete=models.PROTECT, related_name="origin_shipments")
    destination_region = models.ForeignKey(Region, on_delete=models.PROTECT, related_name="destination_shipments")

    origin_city = models.CharField(max_length=80)
    destination_city = models.CharField(max_length=80)
    origin_address = models.TextField(blank=True, default="")
    destination_address = models.TextField(blank=True, default="")
    recipient_name = models.CharField(max_length=120, blank=True, default="")
    recipient_phone = models.CharField(max_length=32, blank=True, default="")

    origin_lat = models.FloatField()
    origin_lon = models.FloatField()
    destination_lat = models.FloatField()
    destination_lon = models.FloatField()

    weight_kg = models.FloatField(default=5.0)
    volume_cm3 = models.FloatField(default=12000.0)
    priority = models.CharField(max_length=24, choices=PRIORITY_CHOICES, default="Standard")
    vehicle_type = models.CharField(max_length=32, default="Cargo Van")

    assigned_agent = models.ForeignKey(
        DeliveryAgent,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_shipments",
    )
    assigned_vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="shipments",
    )

    route_distance_km = models.FloatField(default=0.0)
    actual_route_km = models.FloatField(null=True, blank=True)
    expected_duration_hrs = models.FloatField(default=24.0)
    actual_duration_hrs = models.FloatField(null=True, blank=True)
    warehouse_processing_hrs = models.FloatField(default=1.5)
    weather_condition = models.CharField(max_length=32, default="Clear")
    traffic_level = models.CharField(max_length=24, default="Moderate")
    previous_attempts = models.PositiveIntegerField(default=0)

    status = models.CharField(max_length=36, choices=STATUS_CHOICES, default="Shipment Created", db_index=True)
    is_delayed = models.BooleanField(default=False, db_index=True)
    exception_reason = models.CharField(max_length=255, blank=True, default="")
    proof_of_delivery_note = models.TextField(blank=True, default="")
    proof_of_delivery_file = models.FileField(upload_to="proof_of_delivery/", null=True, blank=True)

    dispatch_timestamp = models.DateTimeField(null=True, blank=True, db_index=True)
    pickup_timestamp = models.DateTimeField(null=True, blank=True)
    estimated_delivery_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    notes = models.TextField(blank=True, default="")
    is_sample_data = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["origin_region", "destination_region"]),
            models.Index(fields=["is_delayed", "created_at"]),
        ]

    def __str__(self):
        return f"{self.tracking_id} ({self.origin_city} -> {self.destination_city})"

    @staticmethod
    def generate_tracking_id() -> str:
        from django.utils import timezone
        stamp = timezone.now().strftime("%Y%m%d")
        suffix = uuid.uuid4().hex[:6].upper()
        return f"LGS-{stamp}-{suffix}"


class ShipmentEvent(models.Model):
    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE, related_name="events")
    status = models.CharField(max_length=36)
    location_city = models.CharField(max_length=80, blank=True, default="")
    notes = models.TextField(blank=True, default="")
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["timestamp"]


class ShipmentAssignment(models.Model):
    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE, related_name="assignments")
    agent = models.ForeignKey(DeliveryAgent, on_delete=models.SET_NULL, null=True, blank=True)
    vehicle = models.ForeignKey(Vehicle, on_delete=models.SET_NULL, null=True, blank=True)
    assigned_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    notes = models.TextField(blank=True, default="")
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-assigned_at"]


class CustomerFeedback(models.Model):
    FEEDBACK_TYPES = [("FEEDBACK", "Delivery Feedback"), ("COMPLAINT", "Delivery Complaint")]
    RESOLUTION_STATUS = [("OPEN", "Open"), ("IN_REVIEW", "In Review"), ("RESOLVED", "Resolved")]

    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE, related_name="feedback_items")
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="feedback_submitted")
    feedback_type = models.CharField(max_length=20, choices=FEEDBACK_TYPES, default="FEEDBACK")
    rating = models.PositiveSmallIntegerField(default=5)
    comment = models.TextField()
    resolution_status = models.CharField(max_length=20, choices=RESOLUTION_STATUS, default="OPEN")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
