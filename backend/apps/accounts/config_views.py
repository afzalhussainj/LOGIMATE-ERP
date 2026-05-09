"""Singleton accounting configuration endpoints for current tenant."""

from __future__ import annotations

from django.http import Http404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import AccountingConfig
from apps.accounts.permissions import ConfigPermission
from apps.accounts.serializers import AccountingConfigSerializer


class TenantAccountingConfigView(APIView):
    permission_classes = [IsAuthenticated, ConfigPermission]

    def get(self, request):
        cfg = AccountingConfig.objects.filter(tenant=request.user.tenant).first()
        if not cfg:
            raise Http404()
        return Response(AccountingConfigSerializer(cfg, context={"request": request}).data)

    def post(self, request):
        if AccountingConfig.objects.filter(tenant=request.user.tenant).exists():
            return Response(
                {"detail": "Accounting configuration already exists. Use PATCH to update."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        ser = AccountingConfigSerializer(data=request.data, context={"request": request})
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(ser.data, status=status.HTTP_201_CREATED)

    def patch(self, request):
        cfg = AccountingConfig.objects.filter(tenant=request.user.tenant).first()
        if not cfg:
            raise Http404()
        ser = AccountingConfigSerializer(cfg, data=request.data, partial=True, context={"request": request})
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(ser.data)
