"""RBAC governance audit matrix exporter."""

from typing import Dict, List
from .models import Permission, Role


def build_rbac_matrix() -> List[Dict]:
    roles = Role.objects.prefetch_related("permissions").order_by("hierarchy_level")
    return [
        {
            "role_code": r.code,
            "role_name": r.name,
            "hierarchy_level": r.hierarchy_level,
            "permission_count": r.permissions.count(),
            "permissions": sorted(r.permissions.values_list("codename", flat=True)),
        }
        for r in roles
    ]


def verify_super_admin_coverage() -> Dict[str, int]:
    total_perms = Permission.objects.count()
    sa = Role.objects.filter(code=Role.SUPER_ADMIN).first()
    sa_count = sa.permissions.count() if sa else 0
    return {"total_permissions": total_perms, "super_admin_permissions": sa_count}
