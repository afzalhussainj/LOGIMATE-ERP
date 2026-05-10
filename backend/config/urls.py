"""
URL configuration for Logimate multi-tenant SaaS backend.
"""
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView


def health_check(request):
    """Simple health check endpoint."""
    return JsonResponse({"status": "ok"})


urlpatterns = [
    # Django Admin (fallback - we use custom platform admin API)
    path("admin/", admin.site.urls),
    # Health check
    path("api/v1/health", health_check, name="health-check"),
    # OpenAPI Schema & Swagger UI
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/v1/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    # App URLs
    path("api/v1/auth/", include("apps.members.urls")),
    path("api/v1/platform/", include("apps.platform.urls")),
    path("api/v1/tenant/", include("apps.tenants.urls")),
    # Agent action registry API (Phase 15+)
    path("api/v1/agent/", include("apps.chatbot.agent_urls")),
]
