from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import CustomerFeedbackViewSet, ShipmentViewSet

router = DefaultRouter()
router.register("feedback", CustomerFeedbackViewSet, basename="customer-feedback")
router.register("", ShipmentViewSet, basename="shipment")

urlpatterns = [path("", include(router.urls))]
