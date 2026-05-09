"""Foundation API routes (mounted under /api/v1/tenant/foundation/)."""

from django.urls import include, path
from rest_framework.routers import SimpleRouter

from apps.foundation.views import (
    BranchViewSet,
    CurrencyViewSet,
    ExchangeRateViewSet,
    JobViewSet,
    PartyViewSet,
)

router = SimpleRouter()
router.register(r"branches", BranchViewSet, basename="foundation-branches")
router.register(r"currencies", CurrencyViewSet, basename="foundation-currencies")
router.register(r"exchange-rates", ExchangeRateViewSet, basename="foundation-exchange-rates")
router.register(r"parties", PartyViewSet, basename="foundation-parties")
router.register(r"jobs", JobViewSet, basename="foundation-jobs")

urlpatterns = [
    path("", include(router.urls)),
]
