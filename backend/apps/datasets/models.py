from django.conf import settings
from django.db import models


class Dataset(models.Model):
    STATUS_CHOICES = [
        ("UPLOADED", "Uploaded"),
        ("VALIDATED", "Validated"),
        ("CLEANED", "Cleaned"),
        ("INVALID", "Invalid"),
    ]

    name = models.CharField(max_length=160)
    description = models.TextField(blank=True, default="")
    source_type = models.CharField(max_length=40, default="UPLOADED")  # UPLOADED | SYNTHETIC_BENCHMARK
    is_synthetic = models.BooleanField(default=False)
    file_format = models.CharField(max_length=16, default="csv")
    current_version = models.PositiveIntegerField(default=1)
    row_count = models.PositiveIntegerField(default=0)
    column_count = models.PositiveIntegerField(default=0)
    quality_score = models.FloatField(default=0.0)
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default="UPLOADED")
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} (v{self.current_version})"


class DatasetVersion(models.Model):
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name="versions")
    version_number = models.PositiveIntegerField()
    file_path = models.CharField(max_length=500)
    original_filename = models.CharField(max_length=255)
    file_size_bytes = models.PositiveBigIntegerField(default=0)
    row_count = models.PositiveIntegerField(default=0)
    column_count = models.PositiveIntegerField(default=0)
    quality_report = models.JSONField(default=dict, blank=True)
    cleaning_report = models.JSONField(default=dict, blank=True)
    is_cleaned = models.BooleanField(default=False)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-version_number"]
        unique_together = ("dataset", "version_number")
