from django.db import models


class Organization(models.Model):
    name = models.CharField(max_length=150, unique=True)
    code = models.CharField(max_length=40, unique=True, db_index=True)
    headquarters_city = models.CharField(max_length=100, default="Gurugram")
    contact_email = models.EmailField(blank=True, default="")
    contact_phone = models.CharField(max_length=32, blank=True, default="")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.code})"


class Region(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="regions")
    name = models.CharField(max_length=80)
    code = models.CharField(max_length=32, unique=True, db_index=True)
    description = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.code})"


class Branch(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="branches")
    region = models.ForeignKey(Region, on_delete=models.PROTECT, related_name="branches")
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=40, unique=True, db_index=True)
    city = models.CharField(max_length=80)
    address = models.TextField(blank=True, default="")
    latitude = models.FloatField(default=28.6139)
    longitude = models.FloatField(default=77.2090)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        indexes = [
            models.Index(fields=["organization", "region", "is_active"], name="idx_branch_org_reg_act"),
        ]

    def __str__(self):
        return f"{self.name} ({self.city})"
