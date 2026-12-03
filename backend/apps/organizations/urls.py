from django.urls import include, path
from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated

from apps.audit.exceptions import log_audit
from apps.rbac.permissions import require_permissions, require_super_admin
from .models import Branch, Organization, Region


class OrganizationSerializer(serializers.ModelSerializer):
    branch_count = serializers.SerializerMethodField()
    region_count = serializers.SerializerMethodField()

    class Meta:
        model = Organization
        fields = [
            "id",
            "name",
            "code",
            "headquarters_city",
            "contact_email",
            "contact_phone",
            "is_active",
            "branch_count",
            "region_count",
            "created_at",
        ]

    def get_branch_count(self, obj):
        return obj.branches.count()

    def get_region_count(self, obj):
        return obj.regions.count()


class RegionSerializer(serializers.ModelSerializer):
    organization_name = serializers.CharField(source="organization.name", read_only=True)

    class Meta:
        model = Region
        fields = ["id", "organization", "organization_name", "name", "code", "description", "created_at"]


class BranchSerializer(serializers.ModelSerializer):
    organization_name = serializers.CharField(source="organization.name", read_only=True)
    region_name = serializers.CharField(source="region.name", read_only=True)

    class Meta:
        model = Branch
        fields = [
            "id",
            "organization",
            "organization_name",
            "region",
            "region_name",
            "name",
            "code",
            "city",
            "address",
            "latitude",
            "longitude",
            "is_active",
            "created_at",
        ]


class OrganizationViewSet(viewsets.ModelViewSet):
    queryset = Organization.objects.all()
    serializer_class = OrganizationSerializer
    pagination_class = None

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsAuthenticated(), require_permissions("organizations.view")()]
        return [IsAuthenticated(), require_super_admin()()]

    def perform_create(self, serializer):
        obj = serializer.save()
        log_audit(request=self.request, action="CREATE", resource_type="Organization", resource_id=str(obj.id), description=f"Created organization {obj.name}")


class RegionViewSet(viewsets.ModelViewSet):
    queryset = Region.objects.select_related("organization").all()
    serializer_class = RegionSerializer
    pagination_class = None

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsAuthenticated()]
        return [IsAuthenticated(), require_super_admin()()]


class BranchViewSet(viewsets.ModelViewSet):
    queryset = Branch.objects.select_related("organization", "region").all()
    serializer_class = BranchSerializer
    filterset_fields = ["organization", "region", "is_active"]
    search_fields = ["name", "code", "city"]

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsAuthenticated(), require_permissions("organizations.view")()]
        return [IsAuthenticated(), require_super_admin()()]

    def perform_create(self, serializer):
        obj = serializer.save()
        log_audit(request=self.request, action="CREATE", resource_type="Branch", resource_id=str(obj.id), description=f"Created branch {obj.name} ({obj.code})")


from rest_framework.routers import DefaultRouter

router = DefaultRouter()
router.register("companies", OrganizationViewSet, basename="organization")
router.register("regions", RegionViewSet, basename="region")
router.register("branches", BranchViewSet, basename="branch")

urlpatterns = [path("", include(router.urls))]
