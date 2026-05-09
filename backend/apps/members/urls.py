"""
URL configuration for members app (authentication endpoints).
"""
from django.urls import path

from .views import CsrfTokenView, LoginView, LogoutView, MeView, RefreshView

urlpatterns = [
    # Support both trailing and non-trailing slash forms.
    path("csrf", CsrfTokenView.as_view(), name="csrf-no-slash"),
    path("csrf/", CsrfTokenView.as_view(), name="csrf"),
    path("login", LoginView.as_view(), name="login-no-slash"),
    path("login/", LoginView.as_view(), name="login"),
    path("refresh", RefreshView.as_view(), name="refresh-no-slash"),
    path("refresh/", RefreshView.as_view(), name="refresh"),
    path("logout", LogoutView.as_view(), name="logout-no-slash"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("me", MeView.as_view(), name="me-no-slash"),
    path("me/", MeView.as_view(), name="me"),
]
