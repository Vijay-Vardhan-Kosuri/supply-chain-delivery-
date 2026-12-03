from django.conf import settings
from django.db import models
from apps.datasets.models import Dataset
from apps.shipments.models import Shipment


class MLModel(models.Model):
    TASK_TYPES = [
        ("REGRESSION", "Delivery Time Prediction (Regression)"),
        ("CLASSIFICATION", "Delivery Delay Prediction (Classification)"),
        ("CLUSTERING", "High-Risk Zone Detection (Clustering)"),
    ]
    DEPLOYMENT_STATUS = [
        ("TRAINED", "Trained"),
        ("EVALUATED", "Evaluated"),
        ("APPROVED", "Approved"),
        ("ACTIVE", "Active (Deployed)"),
        ("INACTIVE", "Inactive"),
    ]

    name = models.CharField(max_length=120)
    algorithm = models.CharField(max_length=80)
    task_type = models.CharField(max_length=24, choices=TASK_TYPES, db_index=True)
    version = models.CharField(max_length=32, default="1.0.0")
    artifact_path = models.CharField(max_length=500)
    training_dataset = models.ForeignKey(Dataset, on_delete=models.SET_NULL, null=True, blank=True, related_name="models")
    metrics = models.JSONField(default=dict, blank=True)
    feature_importance = models.JSONField(default=list, blank=True)
    comparison_results = models.JSONField(default=list, blank=True)
    evaluation_report = models.JSONField(default=dict, blank=True)
    deployment_status = models.CharField(max_length=20, choices=DEPLOYMENT_STATUS, default="TRAINED", db_index=True)
    is_active = models.BooleanField(default=False, db_index=True)
    trained_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="trained_models")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="approved_models")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} v{self.version} ({self.task_type})"


class ModelTrainingRun(models.Model):
    STATUS_CHOICES = [("RUNNING", "Running"), ("COMPLETED", "Completed"), ("FAILED", "Failed")]

    ml_model = models.ForeignKey(MLModel, on_delete=models.SET_NULL, null=True, blank=True, related_name="training_runs")
    dataset = models.ForeignKey(Dataset, on_delete=models.SET_NULL, null=True, blank=True)
    task_type = models.CharField(max_length=24)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="COMPLETED")
    train_rows = models.PositiveIntegerField(default=0)
    test_rows = models.PositiveIntegerField(default=0)
    best_algorithm = models.CharField(max_length=80, blank=True, default="")
    metrics_summary = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True, default="")
    triggered_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class PredictionRecord(models.Model):
    PREDICTION_TYPES = [
        ("DELIVERY_TIME", "Delivery Time Regression"),
        ("DELAY_RISK", "Delivery Delay Classification"),
    ]

    prediction_type = models.CharField(max_length=24, choices=PREDICTION_TYPES, db_index=True)
    ml_model = models.ForeignKey(MLModel, on_delete=models.SET_NULL, null=True, blank=True, related_name="predictions")
    shipment = models.ForeignKey(Shipment, on_delete=models.SET_NULL, null=True, blank=True, related_name="predictions")
    input_payload = models.JSONField(default=dict)
    predicted_duration_hrs = models.FloatField(null=True, blank=True)
    uncertainty_lower_hrs = models.FloatField(null=True, blank=True)
    uncertainty_upper_hrs = models.FloatField(null=True, blank=True)
    estimated_delivery_at = models.DateTimeField(null=True, blank=True)
    delay_probability = models.FloatField(null=True, blank=True)
    predicted_status = models.CharField(max_length=32, blank=True, default="")
    risk_category = models.CharField(max_length=24, blank=True, default="")
    contributing_factors = models.JSONField(default=list, blank=True)
    recommended_action = models.TextField(blank=True, default="")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]


class SystemThresholdConfig(models.Model):
    key = models.CharField(max_length=64, unique=True, default="default")
    low_risk_max_prob = models.FloatField(default=0.20)
    high_risk_min_prob = models.FloatField(default=0.45)
    warehouse_bottleneck_hrs = models.FloatField(default=3.0)
    warehouse_high_util_pct = models.FloatField(default=85.0)
    auto_alert_on_high_risk = models.BooleanField(default=True)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
