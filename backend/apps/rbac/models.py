from django.conf import settings
from django.db import models


class Permission(models.Model):
    codename = models.CharField(max_length=100, unique=True, db_index=True)
    name = models.CharField(max_length=150)
    module = models.CharField(max_length=64, db_index=True)
    description = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["module", "codename"]

    def __str__(self):
        return self.codename


class Role(models.Model):
    SUPER_ADMIN = "SUPER_ADMIN"
    OPERATIONS_MANAGER = "OPERATIONS_MANAGER"
    FLEET_MANAGER = "FLEET_MANAGER"
    WAREHOUSE_MANAGER = "WAREHOUSE_MANAGER"
    DELIVERY_AGENT = "DELIVERY_AGENT"
    DATA_ANALYST = "DATA_ANALYST"
    CUSTOMER = "CUSTOMER"

    code = models.CharField(max_length=50, unique=True, db_index=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, default="")
    hierarchy_level = models.PositiveIntegerField(default=50)
    is_system_role = models.BooleanField(default=False)
    permissions = models.ManyToManyField(Permission, related_name="roles", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["hierarchy_level", "code"]

    def __str__(self):
        return f"{self.name} ({self.code})"


class UserRole(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="user_roles")
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="role_users")
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_roles_history",
    )
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "role")
        indexes = [
            models.Index(fields=["role", "assigned_at"], name="idx_userrole_role_dt"),
        ]

    def __str__(self):
        return f"{self.user} -> {self.role.code}"
