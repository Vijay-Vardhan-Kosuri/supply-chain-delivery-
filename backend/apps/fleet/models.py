from django.conf import settings
from django.db import models
from apps.organizations.models import Organization, Region
from apps.warehouses.models import Warehouse


class Vehicle(models.Model):
    VEHICLE_TYPES = [
        ("Two-Wheeler", "Two-Wheeler"),
        ("Cargo Van", "Cargo Van"),
        ("Light Truck", "Light Truck"),
        ("Heavy Linehaul", "Heavy Linehaul"),
    ]
    STATUS_CHOICES = [
        ("AVAILABLE", "Available"),
        ("ON_ROUTE", "On Route"),
        ("MAINTENANCE", "In Maintenance"),
        ("OUT_OF_SERVICE", "Out of Service"),
    ]

    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="vehicles")
    region = models.ForeignKey(Region, on_delete=models.PROTECT, related_name="vehicles")
    home_warehouse = models.ForeignKey(Warehouse, on_delete=models.SET_NULL, null=True, blank=True, related_name="vehicles")
    registration_number = models.CharField(max_length=40, unique=True, db_index=True)
    vehicle_type = models.CharField(max_length=32, choices=VEHICLE_TYPES, default="Cargo Van")
    capacity_kg = models.FloatField(default=800.0)
    fuel_efficiency_km_per_l = models.FloatField(default=14.0)
    fuel_cost_per_liter = models.FloatField(default=96.0)
    total_distance_km = models.FloatField(default=0.0)
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default="AVAILABLE", db_index=True)
    last_service_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["registration_number"]
        indexes = [
            models.Index(fields=["region", "vehicle_type", "status"], name="idx_veh_reg_type_st"),
        ]

    def __str__(self):
        return f"{self.registration_number} ({self.vehicle_type})"


class DeliveryAgent(models.Model):
    AVAILABILITY_CHOICES = [
        ("AVAILABLE", "Available"),
        ("ON_DELIVERY", "On Delivery"),
        ("OFF_DUTY", "Off Duty"),
    ]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="agent_profile")
    agent_code = models.CharField(max_length=32, unique=True, db_index=True)
    region = models.ForeignKey(Region, on_delete=models.PROTECT, related_name="delivery_agents")
    home_warehouse = models.ForeignKey(Warehouse, on_delete=models.SET_NULL, null=True, blank=True, related_name="delivery_agents")
    assigned_vehicle = models.ForeignKey(Vehicle, on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_agents")
    license_number = models.CharField(max_length=64, blank=True, default="")
    availability_status = models.CharField(max_length=24, choices=AVAILABILITY_CHOICES, default="AVAILABLE")
    max_daily_shipments = models.PositiveIntegerField(default=25)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["agent_code"]

    def __str__(self):
        return f"{self.agent_code} - {self.user.full_name}"
