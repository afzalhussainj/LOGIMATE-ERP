"""
Cookie-based JWT authentication for Django REST Framework.
Implements HTTP-only cookie authentication as primary method.
"""
from typing import Any

from django.conf import settings
from rest_framework import exceptions
from rest_framework.request import Request
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError


class CookieJWTAuthentication(JWTAuthentication):
    """
    Custom JWT authentication class that reads access token from HTTP-only cookie.
    Falls back to Authorization header if cookie is not present (for development).
    """

    def authenticate(self, request: Request) -> tuple[Any, Any] | None:
        """
        Authenticate the request by extracting JWT from cookie or header.
        """
        # First, try to get token from cookie
        cookie_name = getattr(settings, "JWT_COOKIE_NAME", "access_token")
        raw_token = request.COOKIES.get(cookie_name)

        if raw_token is None:
            # Fallback to header-based authentication
            header = self.get_header(request)
            if header is None:
                return None

            raw_token = self.get_raw_token(header)

        if raw_token is None:
            return None

        # Validate token
        try:
            validated_token = self.get_validated_token(raw_token)
            return self.get_user(validated_token), validated_token
        except (InvalidToken, TokenError) as e:
            raise exceptions.AuthenticationFailed(f"Invalid token: {str(e)}")


def set_jwt_cookies(
    response: Any,
    access_token: str,
    refresh_token: str | None = None,
    access_token_max_age: int | None = None,
    refresh_token_max_age: int | None = None,
) -> None:
    """
    Set JWT tokens as HTTP-only cookies in the response.

    Args:
        response: Django/DRF Response object
        access_token: JWT access token string
        refresh_token: JWT refresh token string (optional)
        access_token_max_age: Custom max_age for access token (in seconds), defaults to settings
        refresh_token_max_age: Custom max_age for refresh token (in seconds), defaults to settings
    """
    # Use custom max_age or fall back to settings
    if access_token_max_age is None:
        access_token_max_age = int(settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"].total_seconds())
    if refresh_token_max_age is None:
        refresh_token_max_age = int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds())

    # Access token cookie
    response.set_cookie(
        key=settings.JWT_COOKIE_NAME,
        value=access_token,
        max_age=access_token_max_age,
        path=settings.JWT_COOKIE_PATH,
        secure=settings.JWT_COOKIE_SECURE,
        httponly=settings.JWT_COOKIE_HTTPONLY,
        samesite=settings.JWT_COOKIE_SAMESITE,
        domain=settings.COOKIE_DOMAIN,
    )

    # Refresh token cookie (if provided)
    if refresh_token:
        response.set_cookie(
            key=settings.REFRESH_COOKIE_NAME,
            value=refresh_token,
            max_age=refresh_token_max_age,
            path=settings.REFRESH_COOKIE_PATH,
            secure=settings.REFRESH_COOKIE_SECURE,
            httponly=settings.REFRESH_COOKIE_HTTPONLY,
            samesite=settings.REFRESH_COOKIE_SAMESITE,
            domain=settings.COOKIE_DOMAIN,
        )


def clear_jwt_cookies(response: Any) -> None:
    """
    Clear JWT cookies from the response (for logout).

    Args:
        response: Django/DRF Response object
    """
    # Clear access token cookie
    response.delete_cookie(
        key=settings.JWT_COOKIE_NAME,
        path=settings.JWT_COOKIE_PATH,
        domain=settings.COOKIE_DOMAIN,
        samesite=settings.JWT_COOKIE_SAMESITE,
    )

    # Clear refresh token cookie
    response.delete_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        path=settings.REFRESH_COOKIE_PATH,
        domain=settings.COOKIE_DOMAIN,
        samesite=settings.REFRESH_COOKIE_SAMESITE,
    )


def get_refresh_token_from_cookie(request: Request) -> str | None:
    """
    Extract refresh token from HTTP-only cookie.

    Args:
        request: DRF Request object

    Returns:
        Refresh token string or None
    """
    cookie_name = getattr(settings, "REFRESH_COOKIE_NAME", "refresh_token")
    return request.COOKIES.get(cookie_name)
