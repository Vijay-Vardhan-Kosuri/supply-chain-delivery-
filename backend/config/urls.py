from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@permission_classes([AllowAny])
def api_root_health(request):
    return Response({"service": "LogiSense Intelligence API", "version": "1.0.0", "status": "ok"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/health/", api_root_health, name="api-health"),
    path("api/v1/accounts/", include("apps.accounts.urls")),
    path("api/v1/rbac/", include("apps.rbac.urls")),
    path("api/v1/organizations/", include("apps.organizations.urls")),
    path("api/v1/warehouses/", include("apps.warehouses.urls")),
    path("api/v1/fleet/", include("apps.fleet.urls")),
    path("api/v1/shipments/", include("apps.shipments.urls")),
    path("api/v1/deliveries/", include("apps.deliveries.urls")),
    path("api/v1/routes/", include("apps.routes.urls")),
    path("api/v1/datasets/", include("apps.datasets.urls")),
    path("api/v1/predictions/", include("apps.predictions.urls")),
    path("api/v1/analytics/", include("apps.analytics.urls")),
    path("api/v1/notifications/", include("apps.notifications.urls")),
    path("api/v1/audit/", include("apps.audit.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
