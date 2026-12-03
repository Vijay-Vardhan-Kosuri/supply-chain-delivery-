import pytest
from django.core.exceptions import ValidationError
from rest_framework.test import APIClient
from apps.accounts.validators import EnterpriseComplexityValidator, mask_email


def test_api_health_endpoint():
    client = APIClient()
    res = client.get("/api/v1/health/")
    assert res.status_code == 200
    assert res.data["status"] == "ok"


def test_password_validator_and_masking():
    v = EnterpriseComplexityValidator()
    v.validate("LogiSense@2026")
    with pytest.raises(ValidationError):
        v.validate("weakpass")
    assert mask_email("superadmin@logisense.io") == "su***@logisense.io"
