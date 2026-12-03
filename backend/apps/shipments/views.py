from datetime import timedelta
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.audit.exceptions import log_audit
from apps.fleet.models import DeliveryAgent, Vehicle
from apps.notifications.models import Notification, OperationalAlert
from apps.rbac.permissions import get_user_role_codes, require_permissions, user_has_permission
from .models import CustomerFeedback, Shipment, ShipmentAssignment, ShipmentEvent
from .serializers import (
    CustomerFeedbackSerializer,
    CustomerSafeShipmentSerializer,
    ShipmentSerializer,
)


AGENT_ALLOWED_STATUSES = {
    "Picked Up",
    "Out for Delivery",
    "Delivered",
    "Delivery Attempt Failed",
    "Delayed",
}

WAREHOUSE_ALLOWED_STATUSES = {
    "Pickup Scheduled",
    "At Origin Hub",
    "In Transit",
    "At Destination Hub",
    "Delayed",
}


class ShipmentViewSet(viewsets.ModelViewSet):
    filterset_fields = ["status", "priority", "is_delayed", "origin_region", "destination_region", "vehicle_type"]
    search_fields = ["tracking_id", "origin_city", "destination_city", "recipient_name"]
    ordering_fields = ["created_at", "dispatch_timestamp", "route_distance_km", "weight_kg"]

    def get_serializer_class(self):
        roles = get_user_role_codes(self.request.user)
        if roles == {"CUSTOMER"} and self.action not in ("create",):
            return CustomerSafeShipmentSerializer
        return ShipmentSerializer

    def get_queryset(self):
        user = self.request.user
        qs = (
            Shipment.objects.select_related(
                "customer",
                "origin_warehouse",
                "destination_warehouse",
                "origin_region",
                "destination_region",
                "assigned_agent__user",
                "assigned_vehicle",
            )
            .prefetch_related("events__updated_by")
            .all()
        )
        roles = get_user_role_codes(user)
        if user.is_superuser or "SUPER_ADMIN" in roles or "DATA_ANALYST" in roles or "FLEET_MANAGER" in roles:
            return qs
        if "OPERATIONS_MANAGER" in roles:
            if getattr(user, "assigned_region_id", None):
                return qs.filter(Q(origin_region_id=user.assigned_region_id) | Q(destination_region_id=user.assigned_region_id))
            return qs
        if "WAREHOUSE_MANAGER" in roles:
            if getattr(user, "assigned_warehouse_id", None):
                return qs.filter(Q(origin_warehouse_id=user.assigned_warehouse_id) | Q(destination_warehouse_id=user.assigned_warehouse_id))
            return qs.none()
        if "DELIVERY_AGENT" in roles:
            agent = getattr(user, "agent_profile", None)
            if agent:
                return qs.filter(assigned_agent=agent)
            return qs.none()
        if "CUSTOMER" in roles:
            return qs.filter(customer=user)
        return qs.none()

    def get_permissions(self):
        if self.action in ("list", "retrieve", "track"):
            return [IsAuthenticated(), require_permissions("shipments.view")()]
        if self.action == "create":
            return [IsAuthenticated(), require_permissions("shipments.create")()]
        if self.action in ("update", "partial_update"):
            return [IsAuthenticated(), require_permissions("shipments.edit")()]
        if self.action == "destroy":
            return [IsAuthenticated(), require_permissions("shipments.delete")()]
        return [IsAuthenticated()]

    @transaction.atomic
    def perform_create(self, serializer):
        roles = get_user_role_codes(self.request.user)
        extra = {}
        if "CUSTOMER" in roles and not ("SUPER_ADMIN" in roles or "OPERATIONS_MANAGER" in roles):
            extra["customer"] = self.request.user
            extra["status"] = "Shipment Created"
            extra["assigned_agent"] = None
            extra["assigned_vehicle"] = None
            extra["is_sample_data"] = False
        now = timezone.now()
        exp_hrs = serializer.validated_data.get("expected_duration_hrs", 24.0)
        extra.setdefault("estimated_delivery_at", now + timedelta(hours=exp_hrs))
        shipment = serializer.save(**extra)
        ShipmentEvent.objects.create(
            shipment=shipment,
            status=shipment.status,
            location_city=shipment.origin_city,
            notes="Shipment registered in LogiSense platform.",
            updated_by=self.request.user,
        )
        log_audit(
            request=self.request,
            action="CREATE",
            resource_type="Shipment",
            resource_id=shipment.tracking_id,
            description=f"Created shipment {shipment.tracking_id} ({shipment.origin_city} -> {shipment.destination_city})",
        )

    @action(detail=False, methods=["get"], url_path="track/(?P<tracking_id>[^/.]+)")
    def track(self, request, tracking_id=None):
        shipment = self.get_queryset().filter(tracking_id__iexact=tracking_id).first()
        if not shipment:
            return Response({"detail": "Shipment not found or access denied."}, status=status.HTTP_404_NOT_FOUND)
        serializer = self.get_serializer(shipment)
        return Response(serializer.data)

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def update_status(self, request, pk=None):
        shipment = self.get_object()
        new_status = request.data.get("status")
        location_city = request.data.get("location_city") or shipment.destination_city
        notes = request.data.get("notes") or ""
        exception_reason = request.data.get("exception_reason") or ""

        valid_statuses = {s[0] for s in Shipment.STATUS_CHOICES}
        if new_status not in valid_statuses:
            return Response({"detail": f"Invalid status '{new_status}'."}, status=status.HTTP_400_BAD_REQUEST)

        roles = get_user_role_codes(request.user)
        if "CUSTOMER" in roles and not ("SUPER_ADMIN" in roles or "OPERATIONS_MANAGER" in roles):
            return Response({"detail": "Customers cannot alter shipment status."}, status=status.HTTP_403_FORBIDDEN)

        if "DELIVERY_AGENT" in roles and not ("SUPER_ADMIN" in roles or "OPERATIONS_MANAGER" in roles):
            if new_status not in AGENT_ALLOWED_STATUSES:
                return Response(
                    {"detail": f"Delivery Agents can only transition to: {', '.join(sorted(AGENT_ALLOWED_STATUSES))}."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        if "WAREHOUSE_MANAGER" in roles and not ("SUPER_ADMIN" in roles or "OPERATIONS_MANAGER" in roles):
            if new_status not in WAREHOUSE_ALLOWED_STATUSES:
                return Response(
                    {"detail": f"Warehouse Managers can only transition to: {', '.join(sorted(WAREHOUSE_ALLOWED_STATUSES))}."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        if not user_has_permission(request.user, "shipments.update_status"):
            return Response({"detail": "You do not have permission to update shipment status."}, status=status.HTTP_403_FORBIDDEN)

        now = timezone.now()
        shipment.status = new_status
        if exception_reason:
            shipment.exception_reason = exception_reason
        if request.data.get("proof_of_delivery_note"):
            shipment.proof_of_delivery_note = request.data["proof_of_delivery_note"]
        if request.FILES.get("proof_of_delivery_file"):
            shipment.proof_of_delivery_file = request.FILES["proof_of_delivery_file"]

        if new_status == "Picked Up" and not shipment.pickup_timestamp:
            shipment.pickup_timestamp = now
            if not shipment.dispatch_timestamp:
                shipment.dispatch_timestamp = now
        if new_status == "Delivery Attempt Failed":
            shipment.previous_attempts += 1
        if new_status == "Delayed":
            shipment.is_delayed = True
        if new_status == "Delivered":
            shipment.delivered_at = now
            base_start = shipment.dispatch_timestamp or shipment.created_at
            elapsed = round((now - base_start).total_seconds() / 3600.0, 2)
            shipment.actual_duration_hrs = max(0.5, elapsed)
            if shipment.expected_duration_hrs and elapsed > shipment.expected_duration_hrs * 1.05:
                shipment.is_delayed = True

        shipment.save()

        ShipmentEvent.objects.create(
            shipment=shipment,
            status=new_status,
            location_city=location_city,
            notes=notes or exception_reason or f"Status updated to {new_status}",
            updated_by=request.user,
        )

        # Generate notifications & operational alerts on failures/delays
        if new_status in ("Delayed", "Delivery Attempt Failed", "Returned to Origin"):
            OperationalAlert.objects.create(
                alert_type="DELIVERY_FAILURE" if new_status != "Delayed" else "ACTUAL_DELAY",
                severity="HIGH" if new_status != "Delayed" else "MEDIUM",
                title=f"{new_status}: {shipment.tracking_id}",
                message=f"Shipment {shipment.tracking_id} ({shipment.origin_city} -> {shipment.destination_city}) marked '{new_status}'. {exception_reason}".strip(),
                shipment=shipment,
                region=shipment.destination_region,
            )

        if shipment.customer:
            Notification.objects.create(
                user=shipment.customer,
                title=f"Shipment {shipment.tracking_id}: {new_status}",
                message=f"Your shipment to {shipment.destination_city} is now '{new_status}'.",
                category="SHIPMENT",
                related_tracking_id=shipment.tracking_id,
            )

        log_audit(
            request=request,
            action="STATUS_UPDATE",
            resource_type="Shipment",
            resource_id=shipment.tracking_id,
            description=f"Updated {shipment.tracking_id} status to {new_status}",
        )
        shipment = self.get_queryset().get(pk=shipment.pk)
        return Response(self.get_serializer(shipment).data)

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def assign(self, request, pk=None):
        if not user_has_permission(request.user, "shipments.assign"):
            return Response({"detail": "Permission denied for shipment assignment."}, status=status.HTTP_403_FORBIDDEN)

        shipment = self.get_object()
        agent_id = request.data.get("agent_id")
        vehicle_id = request.data.get("vehicle_id")
        notes = request.data.get("notes", "")

        agent = DeliveryAgent.objects.filter(id=agent_id).first() if agent_id else shipment.assigned_agent
        vehicle = Vehicle.objects.filter(id=vehicle_id).first() if vehicle_id else shipment.assigned_vehicle

        shipment.assigned_agent = agent
        shipment.assigned_vehicle = vehicle
        if vehicle:
            shipment.vehicle_type = vehicle.vehicle_type
            vehicle.status = "ON_ROUTE"
            vehicle.save(update_fields=["status"])
        if agent:
            agent.availability_status = "ON_DELIVERY"
            agent.save(update_fields=["availability_status"])
        if shipment.status == "Shipment Created":
            shipment.status = "Pickup Scheduled"
        shipment.save()

        ShipmentAssignment.objects.create(
            shipment=shipment,
            agent=agent,
            vehicle=vehicle,
            assigned_by=request.user,
            notes=notes,
        )
        ShipmentEvent.objects.create(
            shipment=shipment,
            status=shipment.status,
            location_city=shipment.origin_city,
            notes=f"Assigned agent={agent.agent_code if agent else 'N/A'}, vehicle={vehicle.registration_number if vehicle else 'N/A'}. {notes}".strip(),
            updated_by=request.user,
        )
        if agent:
            Notification.objects.create(
                user=agent.user,
                title=f"New Delivery Assigned: {shipment.tracking_id}",
                message=f"Route {shipment.origin_city} -> {shipment.destination_city} ({shipment.priority}).",
                category="ASSIGNMENT",
                related_tracking_id=shipment.tracking_id,
            )

        log_audit(
            request=request,
            action="UPDATE",
            resource_type="ShipmentAssignment",
            resource_id=shipment.tracking_id,
            description=f"Assigned shipment {shipment.tracking_id}",
        )
        shipment = self.get_queryset().get(pk=shipment.pk)
        return Response(self.get_serializer(shipment).data)


class CustomerFeedbackViewSet(viewsets.ModelViewSet):
    serializer_class = CustomerFeedbackSerializer
    filterset_fields = ["feedback_type", "resolution_status"]

    def get_queryset(self):
        user = self.request.user
        roles = get_user_role_codes(user)
        qs = CustomerFeedback.objects.select_related("shipment", "customer").all()
        if "CUSTOMER" in roles and not ("SUPER_ADMIN" in roles or "OPERATIONS_MANAGER" in roles):
            return qs.filter(customer=user)
        return qs

    def perform_create(self, serializer):
        shipment = serializer.validated_data["shipment"]
        roles = get_user_role_codes(self.request.user)
        if "CUSTOMER" in roles and shipment.customer_id != self.request.user.id:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("You can only submit feedback for your own shipments.")
        fb = serializer.save(customer=self.request.user)
        if fb.feedback_type == "COMPLAINT":
            OperationalAlert.objects.create(
                alert_type="CUSTOMER_COMPLAINT",
                severity="MEDIUM",
                title=f"Customer Complaint: {shipment.tracking_id}",
                message=fb.comment[:300],
                shipment=shipment,
                region=shipment.destination_region,
            )
