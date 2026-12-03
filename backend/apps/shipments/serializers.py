from rest_framework import serializers
from data_science.geospatial.route_analyzer import haversine_km
from .models import CustomerFeedback, CustomerProfile, Shipment, ShipmentAssignment, ShipmentEvent


class ShipmentEventSerializer(serializers.ModelSerializer):
    updated_by_name = serializers.CharField(source="updated_by.full_name", read_only=True)

    class Meta:
        model = ShipmentEvent
        fields = ["id", "status", "location_city", "notes", "updated_by_name", "timestamp"]


class CustomerFeedbackSerializer(serializers.ModelSerializer):
    tracking_id = serializers.CharField(source="shipment.tracking_id", read_only=True)
    customer_name = serializers.CharField(source="customer.full_name", read_only=True)

    class Meta:
        model = CustomerFeedback
        fields = [
            "id",
            "shipment",
            "tracking_id",
            "customer_name",
            "feedback_type",
            "rating",
            "comment",
            "resolution_status",
            "created_at",
        ]
        read_only_fields = ["resolution_status"]


class ShipmentSerializer(serializers.ModelSerializer):
    origin_region_name = serializers.CharField(source="origin_region.name", read_only=True)
    destination_region_name = serializers.CharField(source="destination_region.name", read_only=True)
    origin_warehouse_name = serializers.CharField(source="origin_warehouse.name", read_only=True)
    destination_warehouse_name = serializers.CharField(source="destination_warehouse.name", read_only=True)
    assigned_agent_name = serializers.CharField(source="assigned_agent.user.full_name", read_only=True)
    assigned_agent_code = serializers.CharField(source="assigned_agent.agent_code", read_only=True)
    assigned_vehicle_reg = serializers.CharField(source="assigned_vehicle.registration_number", read_only=True)
    customer_name = serializers.CharField(source="customer.full_name", read_only=True)
    events = ShipmentEventSerializer(many=True, read_only=True)

    class Meta:
        model = Shipment
        fields = [
            "id",
            "tracking_id",
            "customer",
            "customer_name",
            "origin_warehouse",
            "origin_warehouse_name",
            "destination_warehouse",
            "destination_warehouse_name",
            "origin_region",
            "origin_region_name",
            "destination_region",
            "destination_region_name",
            "origin_city",
            "destination_city",
            "origin_address",
            "destination_address",
            "recipient_name",
            "recipient_phone",
            "origin_lat",
            "origin_lon",
            "destination_lat",
            "destination_lon",
            "weight_kg",
            "volume_cm3",
            "priority",
            "vehicle_type",
            "assigned_agent",
            "assigned_agent_name",
            "assigned_agent_code",
            "assigned_vehicle",
            "assigned_vehicle_reg",
            "route_distance_km",
            "actual_route_km",
            "expected_duration_hrs",
            "actual_duration_hrs",
            "warehouse_processing_hrs",
            "weather_condition",
            "traffic_level",
            "previous_attempts",
            "status",
            "is_delayed",
            "exception_reason",
            "proof_of_delivery_note",
            "proof_of_delivery_file",
            "dispatch_timestamp",
            "pickup_timestamp",
            "estimated_delivery_at",
            "delivered_at",
            "notes",
            "is_sample_data",
            "events",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["tracking_id"]

    def validate(self, attrs):
        if attrs.get("weight_kg") is not None and attrs["weight_kg"] <= 0:
            raise serializers.ValidationError({"weight_kg": "Shipment weight must be greater than 0 kg."})
        return attrs

    def create(self, validated_data):
        if not validated_data.get("route_distance_km"):
            straight = haversine_km(
                validated_data["origin_lat"],
                validated_data["origin_lon"],
                validated_data["destination_lat"],
                validated_data["destination_lon"],
            )
            validated_data["route_distance_km"] = round(max(5.0, straight * 1.24), 2)
        if not validated_data.get("volume_cm3"):
            validated_data["volume_cm3"] = round(validated_data.get("weight_kg", 5.0) * 2400.0, 1)
        validated_data["tracking_id"] = Shipment.generate_tracking_id()
        return super().create(validated_data)


class CustomerSafeShipmentSerializer(serializers.ModelSerializer):
    """Restricted view for Customer role — hides internal agents, vehicles, and operational notes."""
    origin_region_name = serializers.CharField(source="origin_region.name", read_only=True)
    destination_region_name = serializers.CharField(source="destination_region.name", read_only=True)
    events = ShipmentEventSerializer(many=True, read_only=True)

    class Meta:
        model = Shipment
        fields = [
            "id",
            "tracking_id",
            "origin_city",
            "destination_city",
            "origin_address",
            "destination_address",
            "origin_region_name",
            "destination_region_name",
            "origin_lat",
            "origin_lon",
            "destination_lat",
            "destination_lon",
            "weight_kg",
            "priority",
            "route_distance_km",
            "status",
            "is_delayed",
            "estimated_delivery_at",
            "delivered_at",
            "events",
            "created_at",
        ]
