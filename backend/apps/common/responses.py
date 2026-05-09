"""
Standardized response helpers.
"""
from typing import Any

from rest_framework import status
from rest_framework.response import Response


def success_response(data: Any = None, message: str | None = None) -> Response:
    """
    Return a standardized success response.
    """
    response_data: dict[str, Any] = {}

    if message:
        response_data["message"] = message

    if data is not None:
        response_data["data"] = data

    # If both are None, just return empty success
    if not response_data:
        response_data = {"success": True}

    return Response(response_data, status=status.HTTP_200_OK)


def error_response(
    message: str, code: str = "error", status_code: int = status.HTTP_400_BAD_REQUEST
) -> Response:
    """
    Return a standardized error response.
    """
    return Response(
        {"error": {"message": message, "code": code}},
        status=status_code,
    )
