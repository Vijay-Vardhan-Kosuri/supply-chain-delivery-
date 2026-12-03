from django.urls import path
from rest_framework import generics, serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.exceptions import log_audit
from .models import Permission, Role
from .permissions import require_permissions, require_super_admin


class PermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Permission
        fields = ["id", "codename", "name", "module", "description"]


class RoleSerializer(serializers.ModelSerializer):
    permissions = PermissionSerializer(many=True, read_only=True)
    permission_ids = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Permission.objects.all(), write_only=True, required=False, source="permissions"
    )
    user_count = serializers.SerializerMethodField()

    class Meta:
        model = Role
        fields = [
            "id",
            "code",
            "name",
            "description",
            "hierarchy_level",
            "is_system_role",
            "permissions",
            "permission_ids",
            "user_count",
            "created_at",
        ]

    def get_user_count(self, obj):
        return obj.primary_users.count()


class PermissionListView(generics.ListAPIView):
    serializer_class = PermissionSerializer
    permission_classes = [IsAuthenticated, require_permissions("roles.view")]
    queryset = Permission.objects.all()
    pagination_class = None


class RoleListCreateView(generics.ListCreateAPIView):
    serializer_class = RoleSerializer
    queryset = Role.objects.prefetch_related("permissions").all()
    pagination_class = None

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated(), require_permissions("roles.view")()]
        return [IsAuthenticated(), require_super_admin()()]

    def perform_create(self, serializer):
        role = serializer.save(is_system_role=False)
        log_audit(
            request=self.request,
            action="CREATE",
            resource_type="Role",
            resource_id=str(role.id),
            description=f"Created role {role.code} ({role.name})",
        )


class RoleDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = RoleSerializer
    queryset = Role.objects.prefetch_related("permissions").all()

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated(), require_permissions("roles.view")()]
        return [IsAuthenticated(), require_super_admin()()]

    def perform_update(self, serializer):
        role = serializer.save()
        log_audit(
            request=self.request,
            action="PERMISSION_CHANGE",
            resource_type="Role",
            resource_id=str(role.id),
            description=f"Updated permissions/config for role {role.code}",
        )

    def destroy(self, request, *args, **kwargs):
        role = self.get_object()
        if role.is_system_role:
            return Response({"detail": "System roles cannot be deleted."}, status=status.HTTP_400_BAD_REQUEST)
        log_audit(
            request=request,
            action="DELETE",
            resource_type="Role",
            resource_id=str(role.id),
            description=f"Deleted custom role {role.code}",
        )
        return super().destroy(request, *args, **kwargs)


urlpatterns = [
    path("permissions/", PermissionListView.as_view(), name="rbac-permissions"),
    path("roles/", RoleListCreateView.as_view(), name="rbac-roles"),
    path("roles/<int:pk>/", RoleDetailView.as_view(), name="rbac-role-detail"),
]
