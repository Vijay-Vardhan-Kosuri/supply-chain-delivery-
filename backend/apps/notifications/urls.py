from django.urls import include, path
from django.utils import timezone
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter

from apps.audit.exceptions import log_audit
from apps.rbac.permissions import get_user_role_codes, require_permissions
from .models import Notification, OperationalAlert


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "title", "message", "category", "related_tracking_id", "is_read", "created_at"]


class OperationalAlertSerializer(serializers.ModelSerializer):
    tracking_id = serializers.CharField(source="shipment.tracking_id", read_only=True)
    region_name = serializers.CharField(source="region.name", read_only=True)
    acknowledged_by_name = serializers.CharField(source="acknowledged_by.full_name", read_only=True)
    resolved_by_name = serializers.CharField(source="resolved_by.full_name", read_only=True)

    class Meta:
        model = OperationalAlert
        fields = [
            "id",
            "alert_type",
            "severity",
            "status",
            "title",
            "message",
            "shipment",
            "tracking_id",
            "region",
            "region_name",
            "acknowledged_by_name",
            "resolved_by_name",
            "resolution_notes",
            "created_at",
            "resolved_at",
        ]


class NotificationViewSet(viewsets.ModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user)

    @action(detail=True, methods=["post"])
    def mark_read(self, request, pk=None):
        notif = self.get_object()
        notif.is_read = True
        notif.save(update_fields=["is_read"])
        return Response(NotificationSerializer(notif).data)

    @action(detail=False, methods=["post"])
    def mark_all_read(self, request):
        self.get_queryset().filter(is_read=False).update(is_read=True)
        return Response({"detail": "All notifications marked as read."})


class OperationalAlertViewSet(viewsets.ModelViewSet):
    serializer_class = OperationalAlertSerializer
    filterset_fields = ["alert_type", "severity", "status", "region"]
    search_fields = ["title", "message", "shipment__tracking_id"]

    def get_queryset(self):
        user = self.request.user
        roles = get_user_role_codes(user)
        qs = OperationalAlert.objects.select_related("shipment", "region", "acknowledged_by", "resolved_by").all()
        if "CUSTOMER" in roles and not ("SUPER_ADMIN" in roles or "OPERATIONS_MANAGER" in roles):
            return qs.none()
        if "OPERATIONS_MANAGER" in roles and getattr(user, "assigned_region_id", None):
            return qs.filter(region_id=user.assigned_region_id)
        return qs

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsAuthenticated(), require_permissions("alerts.view")()]
        return [IsAuthenticated(), require_permissions("alerts.manage")()]

    @action(detail=True, methods=["post"])
    def acknowledge(self, request, pk=None):
        alert = self.get_object()
        alert.status = "ACKNOWLEDGED"
        alert.acknowledged_by = request.user
        alert.save(update_fields=["status", "acknowledged_by"])
        return Response(OperationalAlertSerializer(alert).data)

    @action(detail=True, methods=["post"])
    def resolve(self, request, pk=None):
        alert = self.get_object()
        alert.status = "RESOLVED"
        alert.resolved_by = request.user
        alert.resolution_notes = request.data.get("resolution_notes", "Resolved by operations team.")
        alert.resolved_at = timezone.now()
        alert.save()
        log_audit(request=request, action="ALERT_RESOLVE", resource_type="OperationalAlert", resource_id=str(alert.id), description=f"Resolved alert: {alert.title}")
        return Response(OperationalAlertSerializer(alert).data)


router = DefaultRouter()
router.register("feed", NotificationViewSet, basename="notification")
router.register("alerts", OperationalAlertViewSet, basename="operational-alert")
urlpatterns = [path("", include(router.urls))]
