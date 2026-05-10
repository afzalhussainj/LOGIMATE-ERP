"""REST APIs for Air Export."""

from __future__ import annotations

from decimal import Decimal

from django.db import transaction
from django.db.models import Count, Q, Sum
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.air_export.models import (
    AirExportCommissionRule,
    AirExportDocumentKind,
    AirExportDocumentLog,
    AirExportHAWB,
    AirExportMAWB,
    AirExportStatusHistory,
)
from apps.air_export.permissions import AirExportReadPermission, AirExportWritePermission
from apps.air_export.serializers import (
    AirExportCommissionRuleSerializer,
    AirExportDocumentLogSerializer,
    AirExportHAWBSerializer,
    AirExportMAWBSerializer,
    AirExportStatusHistorySerializer,
    AirExportStatusTransitionSerializer,
    CreateMasterInvoiceSerializer,
)
from apps.air_export.services.commission import preview_job_commission
from apps.air_export.services.documents import (
    build_manifest_payload,
    hawb_airway_bill_payload,
    log_document,
    manifest_html,
    mawb_airway_bill_payload,
    pre_alert_payload,
    shipment_details_payload,
    simple_document_html,
)
from apps.air_export.services.jobs import sync_job_status_from_export_hawb
from apps.air_export.services.master_invoice import create_master_air_export_invoice
from apps.air_export.services.status import (
    assert_next_hawb_status,
    assert_next_mawb_status,
    mawb_is_locked,
)
from apps.foundation.models import Job
from apps.foundation.views import FoundationPagination
from apps.opfinance.serializers import InvoiceSerializer


class AirExportMAWBViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, AirExportWritePermission]
    pagination_class = FoundationPagination
    serializer_class = AirExportMAWBSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["mawb_no", "flight_no", "origin", "destination", "job__job_no"]
    ordering_fields = ["departure_date", "created_at", "mawb_no"]
    ordering = ["-departure_date", "-id"]

    def get_queryset(self):
        qs = AirExportMAWB.objects.filter(tenant=self.request.user.tenant).annotate(
            hawb_count=Count("hawbs", distinct=True)
        )
        job_id = self.request.query_params.get("job")
        if job_id:
            qs = qs.filter(job_id=job_id)
        airline = self.request.query_params.get("airline")
        if airline:
            qs = qs.filter(airline_id=airline)
        st = self.request.query_params.get("status")
        if st:
            qs = qs.filter(status=st)
        return qs.select_related("job", "airline")

    def perform_destroy(self, instance):
        if instance.hawbs.exists():
            raise ValidationError("Remove all HAWBs before deleting this MAWB.")
        super().perform_destroy(instance)

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated, AirExportReadPermission])
    def manifest(self, request, pk=None):
        mawb = self.get_object()
        payload = build_manifest_payload(mawb)
        log_document(
            tenant=request.user.tenant,
            kind=AirExportDocumentKind.MANIFEST.value,
            user=request.user,
            mawb=mawb,
            title="Cargo manifest",
        )
        return Response({"manifest": payload, "html": manifest_html(payload)})

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated, AirExportReadPermission])
    def documents_mawb(self, request, pk=None):
        mawb = self.get_object()
        payload = mawb_airway_bill_payload(mawb)
        log_document(
            tenant=request.user.tenant,
            kind=AirExportDocumentKind.MAWB.value,
            user=request.user,
            mawb=mawb,
            title="MAWB print",
        )
        html = simple_document_html(f"Master airway bill — {mawb.mawb_no}", payload)
        return Response({"payload": payload, "html": html})

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated, AirExportReadPermission])
    def documents_shipment_details(self, request, pk=None):
        mawb = self.get_object()
        payload = shipment_details_payload(mawb)
        log_document(
            tenant=request.user.tenant,
            kind=AirExportDocumentKind.SHIPMENT_DETAILS.value,
            user=request.user,
            mawb=mawb,
            title="Shipment details",
        )
        html = simple_document_html(f"Shipment details — {mawb.mawb_no}", payload)
        return Response({"payload": payload, "html": html})

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated, AirExportReadPermission])
    def documents_pre_alert(self, request, pk=None):
        mawb = self.get_object()
        payload = pre_alert_payload(mawb)
        log_document(
            tenant=request.user.tenant,
            kind=AirExportDocumentKind.PRE_ALERT.value,
            user=request.user,
            mawb=mawb,
            title="Pre-alert",
        )
        html = simple_document_html(f"Pre-alert — {mawb.mawb_no}", payload)
        return Response({"payload": payload, "html": html})

    @action(detail=True, methods=["post"])
    def transition(self, request, pk=None):
        mawb = self.get_object()
        ser = AirExportStatusTransitionSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        new_status = ser.validated_data["status"]
        note = (ser.validated_data.get("note") or "")[:512]
        old_status = mawb.status
        assert_next_mawb_status(old_status, new_status)
        if new_status != old_status:
            mawb.status = new_status
            mawb.save(update_fields=["status", "updated_at"])
            AirExportStatusHistory.objects.create(
                tenant=request.user.tenant,
                mawb=mawb,
                from_status=old_status,
                to_status=new_status,
                changed_by=request.user,
                note=note,
            )
        return Response(AirExportMAWBSerializer(mawb, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def create_master_invoice(self, request, pk=None):
        mawb = self.get_object()
        ser = CreateMasterInvoiceSerializer(data=request.data, context={"request": request})
        ser.is_valid(raise_exception=True)
        lines_in = ser.validated_data["lines"]
        hawb_lines = []
        for row in lines_in:
            hawb_lines.append(
                {
                    "hawb_id": row["hawb_id"],
                    "revenue_account_id": row["revenue_account"].pk,
                    "description": row.get("description") or "",
                    "amount": row["amount"],
                }
            )
        try:
            master, children = create_master_air_export_invoice(
                tenant=request.user.tenant,
                user=request.user,
                mawb=mawb,
                customer_party=ser.validated_data["customer_party"],
                currency=ser.validated_data["currency"],
                exchange_rate=ser.validated_data["exchange_rate"],
                receivable_account=ser.validated_data["receivable_account"],
                document_date=ser.validated_data["document_date"],
                invoice_kind=ser.validated_data["invoice_kind"],
                hawb_lines=hawb_lines,
            )
        except ValueError as e:
            raise ValidationError(str(e)) from e

        total_children = sum(Decimal(str(row["amount"])) for row in hawb_lines)
        master_total = master.lines.aggregate(t=Sum("amount"))["t"] or Decimal("0")

        return Response(
            {
                "master": InvoiceSerializer(master, context={"request": request}).data,
                "children": InvoiceSerializer(children, many=True, context={"request": request}).data,
                "total_children": str(total_children),
                "master_line_total": str(master_total),
            },
            status=status.HTTP_201_CREATED,
        )


class AirExportHAWBViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, AirExportWritePermission]
    pagination_class = FoundationPagination
    serializer_class = AirExportHAWBSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["hawb_no", "job__job_no", "mawb__mawb_no"]
    ordering_fields = ["hawb_no", "created_at", "status"]
    ordering = ["-created_at", "-id"]

    def get_queryset(self):
        qs = AirExportHAWB.objects.filter(tenant=self.request.user.tenant).select_related(
            "mawb", "job", "consignee", "shipper"
        )
        mawb_id = self.request.query_params.get("mawb")
        if mawb_id:
            qs = qs.filter(mawb_id=mawb_id)
        job_id = self.request.query_params.get("job")
        if job_id:
            qs = qs.filter(job_id=job_id)
        st = self.request.query_params.get("status")
        if st:
            qs = qs.filter(status=st)
        return qs

    def perform_destroy(self, instance):
        if mawb_is_locked(instance.mawb.status):
            raise ValidationError("Cannot remove HAWB after MAWB is shipped or completed.")
        super().perform_destroy(instance)

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated, AirExportReadPermission])
    def documents_hawb(self, request, pk=None):
        hawb = self.get_object()
        payload = hawb_airway_bill_payload(hawb)
        log_document(
            tenant=request.user.tenant,
            kind=AirExportDocumentKind.HAWB.value,
            user=request.user,
            mawb=hawb.mawb,
            hawb=hawb,
            title="HAWB print",
        )
        html = simple_document_html(f"House airway bill — {hawb.hawb_no}", payload)
        return Response({"payload": payload, "html": html})

    @action(detail=True, methods=["post"])
    def transition(self, request, pk=None):
        hawb = self.get_object()
        ser = AirExportStatusTransitionSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        new_status = ser.validated_data["status"]
        note = (ser.validated_data.get("note") or "")[:512]
        old_status = hawb.status
        assert_next_hawb_status(old_status, new_status)
        if new_status != old_status:
            with transaction.atomic():
                hawb.status = new_status
                hawb.save(update_fields=["status", "updated_at"])
                AirExportStatusHistory.objects.create(
                    tenant=request.user.tenant,
                    hawb=hawb,
                    from_status=old_status,
                    to_status=new_status,
                    changed_by=request.user,
                    note=note,
                )
                sync_job_status_from_export_hawb(job=hawb.job, hawb_status=new_status)
        return Response(AirExportHAWBSerializer(hawb, context={"request": request}).data)

    @action(
        detail=True,
        methods=["get"],
        permission_classes=[IsAuthenticated, AirExportReadPermission],
        url_path="status-history",
    )
    def status_history(self, request, pk=None):
        hawb = self.get_object()
        qs = AirExportStatusHistory.objects.filter(Q(hawb=hawb) | Q(mawb=hawb.mawb_id)).order_by("-created_at")
        page = self.paginate_queryset(qs)
        ser = AirExportStatusHistorySerializer(page or qs, many=True)
        if page is not None:
            return self.get_paginated_response(ser.data)
        return Response({"results": ser.data})


class AirExportCommissionRuleViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, AirExportWritePermission]
    pagination_class = FoundationPagination
    serializer_class = AirExportCommissionRuleSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["name"]
    ordering = ["name"]

    def get_queryset(self):
        return AirExportCommissionRule.objects.filter(tenant=self.request.user.tenant)


class AirExportCommissionPreviewView(APIView):
    permission_classes = [IsAuthenticated, AirExportReadPermission]

    def get(self, request):
        job_id = request.query_params.get("job")
        rule_id = request.query_params.get("rule")
        hawb_id = request.query_params.get("air_export_hawb")
        if not job_id:
            raise ValidationError({"job": "Query parameter job is required."})
        job = Job.objects.filter(pk=job_id, tenant_id=request.user.tenant_id).first()
        if not job:
            raise ValidationError({"job": "Job not found."})
        data = preview_job_commission(
            job=job,
            rule_id=int(rule_id) if rule_id else None,
            air_export_hawb_id=int(hawb_id) if hawb_id else None,
        )
        return Response(data)


class AirExportDocumentLogViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAuthenticated, AirExportReadPermission]
    pagination_class = FoundationPagination
    serializer_class = AirExportDocumentLogSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["title", "kind", "mawb__mawb_no", "hawb__hawb_no"]
    ordering_fields = ["created_at", "id"]
    ordering = ["-created_at"]

    def get_queryset(self):
        qs = AirExportDocumentLog.objects.filter(tenant=self.request.user.tenant).select_related(
            "mawb", "hawb", "created_by"
        )
        mawb_id = self.request.query_params.get("mawb")
        hawb_id = self.request.query_params.get("hawb")
        if mawb_id:
            qs = qs.filter(mawb_id=mawb_id)
        if hawb_id:
            qs = qs.filter(hawb_id=hawb_id)
        return qs
