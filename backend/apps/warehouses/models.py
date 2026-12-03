from django.db import models
from apps.organizations.models import Branch, Organization, Region


class Warehouse(models.Model):
    WAREHOUSE_TYPES = [
        ("FULFILLMENT", "Fulfillment Center"),
        ("SORTATION", "Sortation Hub"),
        ("LAST_MILE", "Last-Mile Dispatch Center"),
        ("CROSS_DOCK", "Cross-Dock Facility"),
    ]

    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="warehouses")
    region = models.ForeignKey(Region, on_delete=models.PROTECT, related_name="warehouses")
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True, related_name="warehouses")
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=40, unique=True, db_index=True)
    warehouse_type = models.CharField(max_length=24, choices=WAREHOUSE_TYPES, default="SORTATION")
    city = models.CharField(max_length=80)
    address = models.TextField(blank=True, default="")
    latitude = models.FloatField()
    longitude = models.FloatField()
    capacity_units = models.PositiveIntegerField(default=5000)
    current_occupancy_units = models.PositiveIntegerField(default=0)
    avg_processing_hrs = models.FloatField(default=1.5)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        indexes = [
            models.Index(fields=["region", "warehouse_type", "is_active"], name="idx_wh_reg_type_act"),
        ]

    def __str__(self):
        return f"{self.name} ({self.code})"

    @property
    def utilization_pct(self) -> float:
        if not self.capacity_units:
            return 0.0
        return round((self.current_occupancy_units / self.capacity_units) * 100.0, 2)
