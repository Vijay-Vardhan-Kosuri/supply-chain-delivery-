from django.urls import path
from rest_framework import generics, serializers
from rest_framework.permissions import IsAuthenticated

from apps.rbac.permissions import require_permissions
from .models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = [
            "id",
            "actor_email",
            "actor_role",
            "action",
            "resource_type",
            "resource_id",
            "description",
            "metadata",
            "ip_address",
            "created_at",
        ]


class AuditLogListView(generics.ListAPIView):
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated, require_permissions("audit.view")]
    queryset = AuditLog.objects.all()
    filterset_fields = ["action", "resource_type", "actor_role"]
    search_fields = ["actor_email", "description", "resource_id", "resource_type"]
    ordering_fields = ["created_at", "action"]


urlpatterns = [
    path("", AuditLogListView.as_view(), name="audit-log-list"),
]
