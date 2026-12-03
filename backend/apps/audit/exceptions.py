from typing import Any, Dict, Optional
from rest_framework.views import exception_handler
from .models import AuditLog


def get_client_ip(request) -> str:
    if not request:
        return ""
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "")


def log_audit(
    *,
    request=None,
    actor=None,
    action: str,
    resource_type: str,
    resource_id: str = "",
    description: str,
    metadata: Optional[Dict[str, Any]] = None,
) -> AuditLog:
    user = actor or (getattr(request, "user", None) if request and getattr(request.user, "is_authenticated", False) else None)
    email = getattr(user, "email", "") if user else ""
    role_code = ""
    if user and getattr(user, "primary_role", None):
        role_code = user.primary_role.code

    return AuditLog.objects.create(
        actor=user,
        actor_email=email,
        actor_role=role_code,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        description=description,
        metadata=metadata or {},
        ip_address=get_client_ip(request),
    )


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is not None:
        detail = response.data
        if isinstance(detail, dict) and "detail" in detail:
            message = str(detail["detail"])
        elif isinstance(detail, list):
            message = " ".join(str(x) for x in detail)
        else:
            message = "Request validation or authorization error."
        response.data = {
            "error": True,
            "status_code": response.status_code,
            "message": message,
            "details": detail,
        }
    return response
