import json
from pathlib import Path
from django.conf import settings
from django.urls import include, path
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter
from rest_framework.views import APIView

from apps.audit.exceptions import log_audit
from apps.rbac.permissions import get_user_role_codes, require_permissions
from data_science.geospatial.route_analyzer import fetch_osrm_route
from .models import DeliveryRoute, RouteStop


class RouteStopSerializer(serializers.ModelSerializer):
    tracking_id = serializers.CharField(source="shipment.tracking_id", read_only=True)

    class Meta:
        model = RouteStop
        fields = ["id", "sequence_order", "stop_name", "city", "latitude", "longitude", "shipment", "tracking_id", "eta", "completed"]


class DeliveryRouteSerializer(serializers.ModelSerializer):
    stops = RouteStopSerializer(many=True, read_only=True)
    vehicle_reg = serializers.CharField(source="assigned_vehicle.registration_number", read_only=True)
    agent_name = serializers.CharField(source="assigned_agent.user.full_name", read_only=True)
    origin_region_name = serializers.CharField(source="origin_region.name", read_only=True)
    destination_region_name = serializers.CharField(source="destination_region.name", read_only=True)
    detour_pct = serializers.SerializerMethodField()

    class Meta:
        model = DeliveryRoute
        fields = [
            "id",
            "route_code",
            "name",
            "origin_region",
            "origin_region_name",
            "destination_region",
            "destination_region_name",
            "origin_city",
            "destination_city",
            "origin_lat",
            "origin_lon",
            "destination_lat",
            "destination_lon",
            "planned_distance_km",
            "actual_distance_km",
            "detour_pct",
            "estimated_duration_hrs",
            "assigned_vehicle",
            "vehicle_reg",
            "assigned_agent",
            "agent_name",
            "status",
            "delay_frequency_pct",
            "success_rate_pct",
            "route_geometry",
            "stops",
            "created_at",
        ]

    def get_detour_pct(self, obj):
        if not obj.actual_distance_km or not obj.planned_distance_km:
            return 0.0
        return round(((obj.actual_distance_km - obj.planned_distance_km) / obj.planned_distance_km) * 100.0, 2)


class DeliveryRouteViewSet(viewsets.ModelViewSet):
    serializer_class = DeliveryRouteSerializer
    filterset_fields = ["status", "origin_region", "destination_region"]
    search_fields = ["route_code", "name", "origin_city", "destination_city"]

    def get_queryset(self):
        user = self.request.user
        qs = DeliveryRoute.objects.select_related("origin_region", "destination_region", "assigned_vehicle", "assigned_agent__user").prefetch_related("stops__shipment").all()
        roles = get_user_role_codes(user)
        if "DELIVERY_AGENT" in roles and not ("SUPER_ADMIN" in roles or "OPERATIONS_MANAGER" in roles or "FLEET_MANAGER" in roles):
            agent = getattr(user, "agent_profile", None)
            return qs.filter(assigned_agent=agent) if agent else qs.none()
        return qs

    def get_permissions(self):
        if self.action in ("list", "retrieve", "geometry"):
            return [IsAuthenticated(), require_permissions("routes.view")()]
        return [IsAuthenticated(), require_permissions("routes.manage")()]

    def perform_create(self, serializer):
        obj = serializer.save()
        log_audit(request=self.request, action="CREATE", resource_type="DeliveryRoute", resource_id=obj.route_code, description=f"Created route {obj.route_code}")

    @action(detail=True, methods=["get"])
    def geometry(self, request, pk=None):
        route = self.get_object()
        res = fetch_osrm_route(
            route.origin_lat,
            route.origin_lon,
            route.destination_lat,
            route.destination_lon,
            osrm_base_url=settings.OSRM_BASE_URL,
        )
        return Response(res)


class RouteIntelligenceView(APIView):
    permission_classes = [IsAuthenticated, require_permissions("intelligence.routes")]

    def get(self, request):
        report_path = Path(settings.ML_MODELS_DIR) / "route_efficiency_report.json"
        if report_path.exists():
            data = json.loads(report_path.read_text())
        else:
            data = {"corridors": [], "total_corridors_analyzed": 0, "inefficient_corridors_count": 0}

        # Also include live DB route metrics
        db_routes = DeliveryRouteSerializer(DeliveryRoute.objects.all()[:50], many=True).data
        return Response({**data, "active_routes": db_routes})

    def post(self, request):
        """Compute route path & alternative corridor estimate between two coordinates."""
        try:
            olat = float(request.data["origin_lat"])
            olon = float(request.data["origin_lon"])
            dlat = float(request.data["destination_lat"])
            dlon = float(request.data["destination_lon"])
        except (KeyError, TypeError, ValueError):
            return Response({"detail": "Valid origin_lat, origin_lon, destination_lat, destination_lon are required."}, status=status.HTTP_400_BAD_REQUEST)

        primary = fetch_osrm_route(olat, olon, dlat, dlon, osrm_base_url=settings.OSRM_BASE_URL)
        # Provide transparent midpoint hub alternative comparison
        mid_lat = round((olat + dlat) / 2.0 + 0.35, 4)
        mid_lon = round((olon + dlon) / 2.0 - 0.35, 4)
        alt_leg1 = fetch_osrm_route(olat, olon, mid_lat, mid_lon, osrm_base_url=settings.OSRM_BASE_URL, timeout=1.5)
        alt_leg2 = fetch_osrm_route(mid_lat, mid_lon, dlat, dlon, osrm_base_url=settings.OSRM_BASE_URL, timeout=1.5)
        return Response(
            {
                "primary_route": primary,
                "alternative_corridor": {
                    "via_waypoint": [mid_lat, mid_lon],
                    "distance_km": round(alt_leg1["distance_km"] + alt_leg2["distance_km"], 2),
                    "estimated_freeflow_hrs": round(alt_leg1["estimated_freeflow_hrs"] + alt_leg2["estimated_freeflow_hrs"], 2),
                    "geometry": alt_leg1["geometry"] + alt_leg2["geometry"][1:],
                },
            }
        )


router = DefaultRouter()
router.register("list", DeliveryRouteViewSet, basename="delivery-route")

urlpatterns = [
    path("intelligence/", RouteIntelligenceView.as_view(), name="route-intelligence"),
    path("", include(router.urls)),
]
