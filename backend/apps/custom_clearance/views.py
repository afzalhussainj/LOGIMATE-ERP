"""REST APIs — custom clearance job sheets and GD references."""

from __future__ import annotations

from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import HttpResponse
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.custom_clearance.models import (
    ClearanceCostingLine,
    ClearanceJobSheet,
    ClearancePaymentChallan,
    DutyTaxOverrideLog,
    GoodsDeclaration,
    GoodsDeclarationItem,
)
from apps.custom_clearance.permissions import CustomClearanceReadPermission, CustomClearanceWritePermission
from apps.custom_clearance.serializers import (
    ClearanceCostingLineSerializer,
    ClearanceJobSheetSerializer,
    ClearancePaymentChallanSerializer,
    DutyTaxOverrideLogSerializer,
    GoodsDeclarationItemSerializer,
    GoodsDeclarationSerializer,
    RecordClearedSerializer,
    RevertPendingSerializer,
)
from apps.custom_clearance.services.clearance_status import (
    record_goods_declaration_cleared,
    revert_goods_declaration_pending,
)
from apps.custom_clearance.services.costing import sheet_costing_summary
from apps.custom_clearance.services.documents import (
    clearance_record_html,
    clearance_record_payload,
    job_sheet_html,
    job_sheet_payload,
)
from apps.foundation.views import FoundationPagination


class ClearanceJobSheetViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, CustomClearanceWritePermission]
    pagination_class = FoundationPagination
    serializer_class = ClearanceJobSheetSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["job__job_no", "shipper_reference", "house_reference", "vessel_place"]
    ordering_fields = ["job_date", "created_at", "id"]
    ordering = ["-job_date", "-id"]

    def get_queryset(self):
        qs = ClearanceJobSheet.objects.filter(tenant=self.request.user.tenant).select_related(
            "job__primary_customer",
            "branch",
            "salesperson",
        )
        jid = self.request.query_params.get("job")
        if jid:
            qs = qs.filter(job_id=jid)
        return qs

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated, CustomClearanceReadPermission])
    def report_job_sheet(self, request, pk=None):
        sheet = self.get_object()
        payload = job_sheet_payload(sheet)
        fmt = request.query_params.get("format", "json")
        if fmt == "html":
            return HttpResponse(job_sheet_html(payload), content_type="text/html; charset=utf-8")
        return Response(payload)

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated, CustomClearanceReadPermission])
    def costing_summary(self, request, pk=None):
        sheet = self.get_object()
        return Response(sheet_costing_summary(job_sheet=sheet))


class GoodsDeclarationViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, CustomClearanceWritePermission]
    pagination_class = FoundationPagination
    serializer_class = GoodsDeclarationSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["gd_no", "commodity", "container_reference"]
    ordering_fields = ["gd_date", "created_at", "id"]
    ordering = ["-gd_date", "-id"]

    def get_queryset(self):
        qs = (
            GoodsDeclaration.objects.filter(tenant=self.request.user.tenant)
            .select_related("job_sheet", "cleared_by")
            .prefetch_related("items", "status_history")
        )
        js = self.request.query_params.get("job_sheet")
        if js:
            qs = qs.filter(job_sheet_id=js)
        return qs

    @action(detail=True, methods=["post"])
    def record_cleared(self, request, pk=None):
        gd = self.get_object()
        ser = RecordClearedSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            record_goods_declaration_cleared(
                gd=gd,
                user=request.user,
                clearance_reference=ser.validated_data["clearance_reference"],
            )
        except DjangoValidationError as exc:
            detail = getattr(exc, "message_dict", None) or {"detail": exc.messages}
            raise DRFValidationError(detail) from exc
        gd.refresh_from_db()
        return Response(GoodsDeclarationSerializer(gd, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def revert_pending(self, request, pk=None):
        gd = self.get_object()
        ser = RevertPendingSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            revert_goods_declaration_pending(
                gd=gd,
                user=request.user,
                notes=ser.validated_data.get("notes") or "",
            )
        except DjangoValidationError as exc:
            detail = getattr(exc, "message_dict", None) or {"detail": exc.messages}
            raise DRFValidationError(detail) from exc
        gd.refresh_from_db()
        return Response(GoodsDeclarationSerializer(gd, context={"request": request}).data)

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated, CustomClearanceReadPermission])
    def duty_override_logs(self, request, pk=None):
        gd = self.get_object()
        rows = DutyTaxOverrideLog.objects.filter(goods_declaration=gd).order_by("-created_at")
        return Response(DutyTaxOverrideLogSerializer(rows, many=True).data)

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated, CustomClearanceReadPermission])
    def report_clearance_record(self, request, pk=None):
        gd = self.get_object()
        payload = clearance_record_payload(gd)
        fmt = request.query_params.get("format", "json")
        if fmt == "html":
            return HttpResponse(clearance_record_html(payload), content_type="text/html; charset=utf-8")
        return Response(payload)


class GoodsDeclarationItemViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, CustomClearanceWritePermission]
    pagination_class = FoundationPagination
    serializer_class = GoodsDeclarationItemSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["description", "hs_code"]
    ordering = ["id"]

    def get_queryset(self):
        qs = GoodsDeclarationItem.objects.filter(goods_declaration__tenant=self.request.user.tenant).select_related(
            "goods_declaration"
        )
        gd = self.request.query_params.get("goods_declaration")
        if gd:
            qs = qs.filter(goods_declaration_id=gd)
        return qs


class ClearancePaymentChallanViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, CustomClearanceWritePermission]
    pagination_class = FoundationPagination
    serializer_class = ClearancePaymentChallanSerializer
    filter_backends = [OrderingFilter, SearchFilter]
    search_fields = ["challan_no", "bank_name"]
    ordering_fields = ["payment_date", "id"]
    ordering = ["-payment_date", "-id"]

    def get_queryset(self):
        qs = ClearancePaymentChallan.objects.filter(goods_declaration__tenant=self.request.user.tenant).select_related(
            "goods_declaration"
        )
        gd = self.request.query_params.get("goods_declaration")
        if gd:
            qs = qs.filter(goods_declaration_id=gd)
        return qs


class ClearanceCostingLineViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, CustomClearanceWritePermission]
    pagination_class = FoundationPagination
    serializer_class = ClearanceCostingLineSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["description", "job_sheet__job__job_no"]
    ordering = ["id"]

    def get_queryset(self):
        qs = ClearanceCostingLine.objects.filter(job_sheet__tenant=self.request.user.tenant).select_related(
            "job_sheet",
            "goods_declaration",
        )
        js = self.request.query_params.get("job_sheet")
        if js:
            qs = qs.filter(job_sheet_id=js)
        return qs


class CustomClearanceReportsSummaryView(APIView):
    """Lightweight dashboard counts."""

    permission_classes = [IsAuthenticated, CustomClearanceReadPermission]

    def get(self, request):
        tenant = request.user.tenant
        return Response(
            {
                "job_sheet_count": ClearanceJobSheet.objects.filter(tenant=tenant).count(),
                "goods_declaration_count": GoodsDeclaration.objects.filter(tenant=tenant).count(),
                "pending_goods_declaration_count": GoodsDeclaration.objects.filter(
                    tenant=tenant, status="pending"
                ).count(),
                "notice": "Figures reflect internally recorded clearance data only — Logimate does not file customs.",
            }
        )
