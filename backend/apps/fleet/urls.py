from django.db.models import Count, Q
from django.urls import include, path
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter

from apps.audit.exceptions import log_audit
from apps.rbac.permissions import get_user_role_codes, require_permissions
from .models import DeliveryAgent, Vehicle


class VehicleSerializer(serializers.ModelSerializer):
    region_name = serializers.CharField(source="region.name", read_only=True)
    home_warehouse_name = serializers.CharField(source="home_warehouse.name", read_only=True)
    active_shipments_count = serializers.SerializerMethodField()
    estimated_cost_per_km = serializers.SerializerMethodField()

    class Meta:
        model = Vehicle
        fields = [
            "id",
            "organization",
            "region",
            "region_name",
            "home_warehouse",
            "home_warehouse_name",
            "registration_number",
            "vehicle_type",
            "capacity_kg",
            "fuel_efficiency_km_per_l",
            "fuel_cost_per_liter",
            "estimated_cost_per_km",
            "total_distance_km",
            "status",
            "last_service_date",
            "active_shipments_count",
            "created_at",
        ]

    def get_active_shipments_count(self, obj):
        return obj.shipments.exclude(status__in=["Delivered", "Returned to Origin"]).count()

    def get_estimated_cost_per_km(self, obj):
        if obj.fuel_efficiency_km_per_l <= 0:
            return 0.0
        return round(obj.fuel_cost_per_liter / obj.fuel_efficiency_km_per_l, 2)


class DeliveryAgentSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source="user.full_name", read_only=True)
    email = serializers.CharField(source="user.email", read_only=True)
    phone = serializers.CharField(source="user.phone", read_only=True)
    region_name = serializers.CharField(source="region.name", read_only=True)
    vehicle_registration = serializers.CharField(source="assigned_vehicle.registration_number", read_only=True)
    active_deliveries = serializers.SerializerMethodField()
    completed_deliveries = serializers.SerializerMethodField()

    class Meta:
        model = DeliveryAgent
        fields = [
            "id",
            "user",
            "full_name",
            "email",
            "phone",
            "agent_code",
            "region",
            "region_name",
            "home_warehouse",
            "assigned_vehicle",
            "vehicle_registration",
            "license_number",
            "availability_status",
            "max_daily_shipments",
            "active_deliveries",
            "completed_deliveries",
            "created_at",
        ]

    def get_active_deliveries(self, obj):
        return obj.assigned_shipments.exclude(status__in=["Delivered", "Returned to Origin"]).count()

    def get_completed_deliveries(self, obj):
        return obj.assigned_shipments.filter(status="Delivered").count()


class VehicleViewSet(viewsets.ModelViewSet):
    serializer_class = VehicleSerializer
    filterset_fields = ["vehicle_type", "status", "region"]
    search_fields = ["registration_number", "vehicle_type"]

    def get_queryset(self):
        user = self.request.user
        qs = Vehicle.objects.select_related("region", "home_warehouse", "organization").all()
        roles = get_user_role_codes(user)
        if "OPERATIONS_MANAGER" in roles and getattr(user, "assigned_region_id", None):
            return qs.filter(region_id=user.assigned_region_id)
        return qs

    def get_permissions(self):
        if self.action in ("list", "retrieve", "utilization"):
            return [IsAuthenticated(), require_permissions("fleet.view")()]
        return [IsAuthenticated(), require_permissions("fleet.manage")()]

    def perform_create(self, serializer):
        obj = serializer.save()
        log_audit(request=self.request, action="CREATE", resource_type="Vehicle", resource_id=str(obj.id), description=f"Registered vehicle {obj.registration_number}")

    def perform_update(self, serializer):
        obj = serializer.save()
        log_audit(request=self.request, action="UPDATE", resource_type="Vehicle", resource_id=str(obj.id), description=f"Updated vehicle {obj.registration_number} status={obj.status}")

    @action(detail=False, methods=["get"])
    def utilization(self, request):
        qs = self.get_queryset()
        total = qs.count()
        by_status = {row["status"]: row["count"] for row in qs.values("status").annotate(count=Count("id"))}
        by_type = []
        for vt, _ in Vehicle.VEHICLE_TYPES:
            sub = qs.filter(vehicle_type=vt)
            cnt = sub.count()
            if cnt:
                on_route = sub.filter(status="ON_ROUTE").count()
                by_type.append(
                    {
                        "vehicle_type": vt,
                        "total": cnt,
                        "on_route": on_route,
                        "available": sub.filter(status="AVAILABLE").count(),
                        "utilization_pct": round((on_route / cnt) * 100.0, 2),
                    }
                )
        on_route_total = by_status.get("ON_ROUTE", 0)
        return Response(
            {
                "total_vehicles": total,
                "status_breakdown": by_status,
                "fleet_utilization_pct": round((on_route_total / total) * 100.0, 2) if total else 0.0,
                "by_type": by_type,
            }
        )


class DeliveryAgentViewSet(viewsets.ModelViewSet):
    serializer_class = DeliveryAgentSerializer
    filterset_fields = ["availability_status", "region"]
    search_fields = ["agent_code", "user__full_name", "user__email"]

    def get_queryset(self):
        user = self.request.user
        qs = DeliveryAgent.objects.select_related("user", "region", "home_warehouse", "assigned_vehicle").all()
        roles = get_user_role_codes(user)
        if "DELIVERY_AGENT" in roles and not ("SUPER_ADMIN" in roles or "OPERATIONS_MANAGER" in roles or "FLEET_MANAGER" in roles):
            return qs.filter(user=user)
        if "OPERATIONS_MANAGER" in roles and getattr(user, "assigned_region_id", None):
            return qs.filter(region_id=user.assigned_region_id)
        return qs

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsAuthenticated(), require_permissions("agents.view")()]
        return [IsAuthenticated(), require_permissions("agents.manage")()]


router = DefaultRouter()
router.register("vehicles", VehicleViewSet, basename="vehicle")
router.register("agents", DeliveryAgentViewSet, basename="delivery-agent")
urlpatterns = [path("", include(router.urls))]
