from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    ACTION_CHOICES = [
        ("CREATE", "Create"),
        ("UPDATE", "Update"),
        ("DELETE", "Delete"),
        ("LOGIN", "Login"),
        ("LOGOUT", "Logout"),
        ("FAILED_LOGIN", "Failed Login"),
        ("PERMISSION_CHANGE", "Permission Change"),
        ("MODEL_TRAIN", "Model Train"),
        ("MODEL_DEPLOY", "Model Deploy"),
        ("DATASET_UPLOAD", "Dataset Upload"),
        ("EXPORT", "Report Export"),
        ("ALERT_RESOLVE", "Alert Resolve"),
        ("STATUS_UPDATE", "Status Update"),
    ]

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    actor_email = models.CharField(max_length=255, blank=True, default="")
    actor_role = models.CharField(max_length=64, blank=True, default="")
    action = models.CharField(max_length=32, choices=ACTION_CHOICES, db_index=True)
    resource_type = models.CharField(max_length=80, db_index=True)
    resource_id = models.CharField(max_length=80, blank=True, default="")
    description = models.TextField()
    metadata = models.JSONField(default=dict, blank=True)
    ip_address = models.CharField(max_length=64, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["resource_type", "created_at"]),
            models.Index(fields=["action", "created_at"]),
        ]

    def __str__(self):
        return f"[{self.created_at}] {self.actor_email} - {self.action} {self.resource_type}"
