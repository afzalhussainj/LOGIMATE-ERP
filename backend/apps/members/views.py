"""
Authentication views implementing cookie-based JWT flow.
Endpoints: login, refresh, logout, me.
"""
import logging
import os
from datetime import timedelta

from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.serializers import TokenRefreshSerializer

from apps.common.authentication import (
    clear_jwt_cookies,
    get_refresh_token_from_cookie,
    set_jwt_cookies,
)
from apps.common.responses import error_response

from .serializers import LoginSerializer, LoginSuccessSerializer, SessionPayloadSerializer

logger = logging.getLogger(__name__)


@extend_schema_view(
    post=extend_schema(
        summary="User login",
        description="Authenticate user and set JWT tokens in HTTP-only cookies. Use /api/v1/auth/me for full session payload.",
        request=LoginSerializer,
        responses={200: LoginSuccessSerializer},
    )
)
class LoginView(APIView):
    """
    User login endpoint.
    Authenticates user and sets JWT tokens as HTTP-only cookies.
    Returns lightweight success payload.
    """

    permission_classes = [AllowAny]

    @method_decorator(ensure_csrf_cookie)
    def post(self, request: Request) -> Response:
        """Handle login request."""
        serializer = LoginSerializer(data=request.data, context={"request": request})

        if not serializer.is_valid():
            return error_response(
                message="Invalid credentials",
                code="invalid_credentials",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )

        user = serializer.validated_data["user"]
        remember_me = serializer.validated_data.get("remember_me", False)

        # Generate JWT tokens
        refresh = RefreshToken.for_user(user)
        access_token = str(refresh.access_token)
        refresh_token = str(refresh)

        # Create lightweight response (session data available via /auth/me)
        response = Response({"message": "Login successful"}, status=status.HTTP_200_OK)

        # Calculate token expiration times
        access_token_max_age = None
        refresh_token_max_age = None

        if remember_me:
            # Extended TTL for remember_me (configurable via environment variables)
            remember_me_access_days = int(os.getenv("REMEMBER_ME_ACCESS_TOKEN_DAYS", "30"))
            remember_me_refresh_days = int(os.getenv("REMEMBER_ME_REFRESH_TOKEN_DAYS", "90"))

            access_token_max_age = int(timedelta(days=remember_me_access_days).total_seconds())
            refresh_token_max_age = int(timedelta(days=remember_me_refresh_days).total_seconds())

        # Set JWT tokens as HTTP-only cookies
        set_jwt_cookies(
            response,
            access_token,
            refresh_token,
            access_token_max_age=access_token_max_age,
            refresh_token_max_age=refresh_token_max_age,
        )

        logger.info(f"User {user.email} logged in successfully (remember_me={remember_me})")

        return response


@extend_schema_view(
    get=extend_schema(
        summary="Get CSRF token",
        description="Sets CSRF cookie for frontend apps before state-changing requests.",
        responses={200: dict},
    )
)
class CsrfTokenView(APIView):
    """Issue CSRF cookie for SPA clients."""

    permission_classes = [AllowAny]

    @method_decorator(ensure_csrf_cookie)
    def get(self, request: Request) -> Response:
        return Response({"message": "CSRF cookie set"}, status=status.HTTP_200_OK)


@extend_schema_view(
    post=extend_schema(
        summary="Refresh access token",
        description="Refresh access token using refresh token from HTTP-only cookie. Implements token rotation.",
        responses={200: SessionPayloadSerializer},
    )
)
class RefreshView(APIView):
    """
    Token refresh endpoint.
    Reads refresh token from HTTP-only cookie, validates it,
    and issues new access token (and rotates refresh token if configured).
    
    Note: CSRF exempt because refresh tokens are already HttpOnly cookies,
    and refresh endpoint validates the refresh token itself.
    """

    permission_classes = [AllowAny]

    def post(self, request: Request) -> Response:
        """Handle token refresh request."""
        # Get refresh token from cookie
        refresh_token_str = get_refresh_token_from_cookie(request)

        if not refresh_token_str:
            return error_response(
                message="Refresh token not found",
                code="refresh_token_missing",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )

        try:
            token_serializer = TokenRefreshSerializer(data={"refresh": refresh_token_str})
            token_serializer.is_valid(raise_exception=True)

            access_token = token_serializer.validated_data["access"]
            rotated_refresh_token = token_serializer.validated_data.get("refresh")

            # Resolve current user from incoming refresh token payload
            incoming_refresh = RefreshToken(refresh_token_str)
            from apps.members.models import User

            user_id = incoming_refresh.payload.get("user_id")
            user = User.objects.get(id=user_id, is_active=True)

            # Prepare session payload
            session_serializer = SessionPayloadSerializer(user)
            response = Response(session_serializer.data, status=status.HTTP_200_OK)

            # Set new tokens as cookies
            set_jwt_cookies(response, access_token, rotated_refresh_token or refresh_token_str)

            logger.info(f"Token refreshed for user {user.email}")

            return response

        except (InvalidToken, TokenError) as e:
            logger.warning(f"Invalid refresh token: {str(e)}")
            return error_response(
                message="Invalid or expired refresh token",
                code="invalid_refresh_token",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )
        except Exception as e:
            logger.error(f"Error during token refresh: {str(e)}")
            return error_response(
                message="Token refresh failed",
                code="refresh_failed",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


@extend_schema_view(
    post=extend_schema(
        summary="User logout",
        description="Logout user by blacklisting refresh token and clearing JWT cookies",
        responses={200: dict},
    )
)
class LogoutView(APIView):
    """
    User logout endpoint.
    Blacklists the refresh token and clears JWT cookies.
    """

    permission_classes = [IsAuthenticated]

    @method_decorator(csrf_protect)
    def post(self, request: Request) -> Response:
        """Handle logout request."""
        # Get refresh token from cookie
        refresh_token_str = get_refresh_token_from_cookie(request)

        if refresh_token_str:
            try:
                # Blacklist the refresh token
                refresh = RefreshToken(refresh_token_str)
                refresh.blacklist()
                logger.info(f"User {request.user.email} logged out successfully")
            except Exception as e:
                logger.warning(f"Error blacklisting token during logout: {str(e)}")

        # Clear cookies regardless of blacklist success
        response = Response(
            {"message": "Logged out successfully"},
            status=status.HTTP_200_OK,
        )
        clear_jwt_cookies(response)

        return response


@extend_schema_view(
    get=extend_schema(
        summary="Get current user session",
        description="Returns current user's session information including tenant and modules",
        responses={200: SessionPayloadSerializer},
    )
)
class MeView(APIView):
    """
    Current user endpoint.
    Returns session payload for the authenticated user.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        """Return current user's session payload."""
        serializer = SessionPayloadSerializer(request.user)
        return Response(serializer.data, status=status.HTTP_200_OK)
