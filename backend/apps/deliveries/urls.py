from django.urls import include, path
from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.routers import DefaultRouter

from apps.rbac.permissions import get_user_role_codes, require_permissions
from .models import DeliveryRecord


class DeliveryRecordSerializer(serializers.ModelSerializer):
    tracking_id = serializers.CharField(source="shipment.tracking_id", read_only=True)
    origin_city = serializers.CharField(source="shipment.origin_city", read_only=True)
    destination_city = serializers.CharField(source="shipment.destination_city", read_only=True)
    shipment_status = serializers.CharField(source="shipment.status", read_only=True)
    priority = serializers.CharField(source="shipment.priority", read_only=True)
    agent_name = serializers.CharField(source="agent.user.full_name", read_only=True)
    agent_code = serializers.CharField(source="agent.agent_code", read_only=True)
    vehicle_reg = serializers.CharField(source="vehicle.registration_number", read_only=True)

    class Meta:
        model = DeliveryRecord
        fields = [
            "id",
            "shipment",
            "tracking_id",
            "origin_city",
            "destination_city",
            "shipment_status",
            "priority",
            "agent",
            "agent_name",
            "agent_code",
            "vehicle",
            "vehicle_reg",
            "scheduled_date",
            "scheduled_window",
            "attempt_count",
            "delivery_outcome",
            "pod_verified",
            "updated_at",
        ]


class DeliveryRecordViewSet(viewsets.ModelViewSet):
    serializer_class = DeliveryRecordSerializer
    filterset_fields = ["scheduled_date", "delivery_outcome", "pod_verified"]
    search_fields = ["shipment__tracking_id", "agent__agent_code", "shipment__destination_city"]

    def get_queryset(self):
        user = self.request.user
        qs = DeliveryRecord.objects.select_related("shipment", "agent__user", "vehicle").all()
        roles = get_user_role_codes(user)
        if "DELIVERY_AGENT" in roles and not ("SUPER_ADMIN" in roles or "OPERATIONS_MANAGER" in roles):
            agent = getattr(user, "agent_profile", None)
            return qs.filter(agent=agent) if agent else qs.none()
        return qs

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsAuthenticated(), require_permissions("deliveries.view")()]
        return [IsAuthenticated(), require_permissions("deliveries.manage")()]


router = DefaultRouter()
router.register("", DeliveryRecordViewSet, basename="delivery-record")
urlpatterns = [path("", include(router.urls))]
