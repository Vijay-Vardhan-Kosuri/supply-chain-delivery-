from django.db.models import Avg, Count, Q
from django.urls import include, path
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter

from apps.audit.exceptions import log_audit
from apps.rbac.permissions import get_user_role_codes, require_permissions
from .models import Warehouse


class WarehouseSerializer(serializers.ModelSerializer):
    region_name = serializers.CharField(source="region.name", read_only=True)
    utilization_pct = serializers.FloatField(read_only=True)
    inbound_count = serializers.SerializerMethodField()
    outbound_count = serializers.SerializerMethodField()

    class Meta:
        model = Warehouse
        fields = [
            "id",
            "organization",
            "region",
            "region_name",
            "branch",
            "name",
            "code",
            "warehouse_type",
            "city",
            "address",
            "latitude",
            "longitude",
            "capacity_units",
            "current_occupancy_units",
            "utilization_pct",
            "avg_processing_hrs",
            "is_active",
            "inbound_count",
            "outbound_count",
            "created_at",
        ]

    def get_inbound_count(self, obj):
        return obj.destination_shipments.exclude(status__in=["Delivered", "Returned to Origin"]).count()

    def get_outbound_count(self, obj):
        return obj.origin_shipments.exclude(status__in=["Delivered", "Returned to Origin"]).count()


class WarehouseViewSet(viewsets.ModelViewSet):
    serializer_class = WarehouseSerializer
    filterset_fields = ["region", "warehouse_type", "is_active"]
    search_fields = ["name", "code", "city"]

    def get_queryset(self):
        user = self.request.user
        qs = Warehouse.objects.select_related("region", "organization", "branch").all()
        roles = get_user_role_codes(user)
        if "SUPER_ADMIN" in roles or user.is_superuser:
            return qs
        if "WAREHOUSE_MANAGER" in roles and getattr(user, "assigned_warehouse_id", None):
            return qs.filter(id=user.assigned_warehouse_id)
        if "OPERATIONS_MANAGER" in roles and getattr(user, "assigned_region_id", None):
            return qs.filter(region_id=user.assigned_region_id)
        return qs

    def get_permissions(self):
        if self.action in ("list", "retrieve", "performance"):
            return [IsAuthenticated(), require_permissions("warehouses.view")()]
        return [IsAuthenticated(), require_permissions("warehouses.manage")()]

    def perform_create(self, serializer):
        obj = serializer.save()
        log_audit(request=self.request, action="CREATE", resource_type="Warehouse", resource_id=str(obj.id), description=f"Created warehouse {obj.name} ({obj.code})")

    def perform_update(self, serializer):
        obj = serializer.save()
        log_audit(request=self.request, action="UPDATE", resource_type="Warehouse", resource_id=str(obj.id), description=f"Updated warehouse {obj.code}")

    @action(detail=True, methods=["get"])
    def performance(self, request, pk=None):
        wh = self.get_object()
        inbound = wh.destination_shipments.all()
        outbound = wh.origin_shipments.all()
        delayed_out = outbound.filter(Q(status="Delayed") | Q(is_delayed=True)).count()
        total_out = outbound.count()
        return Response(
            {
                "warehouse_id": wh.id,
                "code": wh.code,
                "name": wh.name,
                "utilization_pct": wh.utilization_pct,
                "avg_processing_hrs": wh.avg_processing_hrs,
                "inbound_total": inbound.count(),
                "outbound_total": total_out,
                "pending_dispatch": outbound.filter(status__in=["Shipment Created", "Pickup Scheduled", "At Origin Hub"]).count(),
                "outbound_delay_rate_pct": round((delayed_out / total_out) * 100.0, 2) if total_out else 0.0,
                "bottleneck_flag": wh.utilization_pct > 85.0 or wh.avg_processing_hrs > 3.0,
            }
        )


router = DefaultRouter()
router.register("", WarehouseViewSet, basename="warehouse")
urlpatterns = [path("", include(router.urls))]
