import pytest
from apps.rbac.matrix_service import build_rbac_matrix, verify_super_admin_coverage


@pytest.mark.django_db
def test_rbac_matrix_and_super_admin_coverage():
    matrix = build_rbac_matrix()
    codes = {row["role_code"] for row in matrix}
    assert {"SUPER_ADMIN", "OPERATIONS_MANAGER", "FLEET_MANAGER", "WAREHOUSE_MANAGER", "DELIVERY_AGENT", "DATA_ANALYST", "CUSTOMER"}.issubset(codes)
    cov = verify_super_admin_coverage()
    assert cov["total_permissions"] > 0
    assert cov["super_admin_permissions"] == cov["total_permissions"]
