from typing import Set
from rest_framework.permissions import BasePermission


def get_user_role_codes(user) -> Set[str]:
    if not user or not user.is_authenticated:
        return set()
    codes = set(user.user_roles.values_list("role__code", flat=True))
    if getattr(user, "primary_role", None):
        codes.add(user.primary_role.code)
    return codes


def get_user_permissions(user) -> Set[str]:
    if not user or not user.is_authenticated:
        return set()
    if getattr(user, "is_superuser", False) or "SUPER_ADMIN" in get_user_role_codes(user):
        from .models import Permission
        return set(Permission.objects.values_list("codename", flat=True)) | {"*"}

    perms = set()
    if getattr(user, "primary_role", None):
        perms.update(user.primary_role.permissions.values_list("codename", flat=True))
    for ur in user.user_roles.select_related("role").prefetch_related("role__permissions"):
        perms.update(ur.role.permissions.values_list("codename", flat=True))
    return perms


def user_has_permission(user, codename: str) -> bool:
    if not user or not user.is_authenticated or not user.is_active:
        return False
    if getattr(user, "is_superuser", False) or "SUPER_ADMIN" in get_user_role_codes(user):
        return True
    return codename in get_user_permissions(user)


class HasRBACPermission(BasePermission):
    """
    Checks `required_permissions` (all must match) or `any_permissions` (at least one).
    """
    required_permissions = ()
    any_permissions = ()

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        if getattr(user, "is_superuser", False) or "SUPER_ADMIN" in get_user_role_codes(user):
            return True

        user_perms = get_user_permissions(user)
        req = getattr(view, "required_permissions", self.required_permissions)
        any_p = getattr(view, "any_permissions", self.any_permissions)

        if req and not all(p in user_perms for p in req):
            return False
        if any_p and not any(p in user_perms for p in any_p):
            return False
        return True


def require_permissions(*codenames: str):
    class _RequiredPermission(HasRBACPermission):
        required_permissions = codenames

    return _RequiredPermission


def require_any_permission(*codenames: str):
    class _AnyPermission(HasRBACPermission):
        any_permissions = codenames

    return _AnyPermission


def require_super_admin():
    class _SuperAdminOnly(BasePermission):
        def has_permission(self, request, view):
            user = request.user
            if not user or not user.is_authenticated or not user.is_active:
                return False
            return bool(user.is_superuser or "SUPER_ADMIN" in get_user_role_codes(user))

    return _SuperAdminOnly
