"""REST APIs for Sea Export."""

from __future__ import annotations

from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Count, Sum
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.foundation.views import FoundationPagination
from apps.opfinance.serializers import InvoiceSerializer
from apps.sea_export.models import (
    SeaExportBooking,
    SeaExportContainer,
    SeaExportDocumentKind,
    SeaExportDocumentLog,
    SeaExportHBL,
    SeaExportLoadPlan,
    SeaExportLoadPlanLine,
    SeaExportMBL,
    SeaExportPort,
    SeaExportVessel,
)
from apps.sea_export.permissions import SeaExportReadPermission, SeaExportWritePermission
from apps.sea_export.serializers import (
    CreateSeaExportMasterInvoiceSerializer,
    SeaExportBookingSerializer,
    SeaExportBookingTransitionSerializer,
    SeaExportContainerSerializer,
    SeaExportContainerTransitionSerializer,
    SeaExportHBLSerializer,
    SeaExportLoadPlanLineSerializer,
    SeaExportLoadPlanSerializer,
    SeaExportMBLSerializer,
    SeaExportPortSerializer,
    SeaExportVesselSerializer,
)
from apps.sea_export.services.documents import (
    bl_print_html,
    bl_print_payload,
    booking_confirmation_html,
    booking_confirmation_payload,
    manifest_html,
    manifest_payload,
    shipment_details_html,
    shipment_details_payload,
)
from apps.sea_export.services.master_invoice import create_master_sea_export_invoice
from apps.sea_export.services.status import transition_booking_status, transition_container_status


class SeaExportBookingViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, SeaExportWritePermission]
    pagination_class = FoundationPagination
    serializer_class = SeaExportBookingSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["booking_no", "job__job_no", "customer__display_name"]
    ordering_fields = ["booking_date", "created_at"]
    ordering = ["-booking_date", "-id"]

    def get_queryset(self):
        qs = SeaExportBooking.objects.filter(tenant=self.request.user.tenant).select_related(
            "customer", "shipper", "job", "pol", "pod", "branch"
        )
        cid = self.request.query_params.get("customer")
        if cid:
            qs = qs.filter(customer_id=cid)
        fd = self.request.query_params.get("date_from")
        td = self.request.query_params.get("date_to")
        if fd:
            qs = qs.filter(booking_date__gte=fd)
        if td:
            qs = qs.filter(booking_date__lte=td)
        return qs

    @action(detail=True, methods=["post"])
    def transition(self, request, pk=None):
        booking = self.get_object()
        ser = SeaExportBookingTransitionSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            transition_booking_status(booking, ser.validated_data["status"])
        except DjangoValidationError as exc:
            detail = getattr(exc, "message_dict", None) or {"detail": exc.messages}
            raise DRFValidationError(detail) from exc
        booking.refresh_from_db()
        return Response(SeaExportBookingSerializer(booking, context={"request": request}).data)

    @action(
        detail=True,
        methods=["get"],
        permission_classes=[IsAuthenticated, SeaExportReadPermission],
    )
    def documents_booking_confirmation(self, request, pk=None):
        booking = self.get_object()
        payload = booking_confirmation_payload(booking)
        html = booking_confirmation_html(payload)
        SeaExportDocumentLog.objects.create(
            tenant=request.user.tenant,
            kind=SeaExportDocumentKind.BOOKING_CONFIRMATION,
            booking=booking,
            generated_by=request.user,
        )
        return Response({"payload": payload, "html": html})


class SeaExportMBLViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, SeaExportWritePermission]
    pagination_class = FoundationPagination
    serializer_class = SeaExportMBLSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["mbl_no", "voyage_no", "booking__booking_no"]
    ordering_fields = ["etd", "created_at"]
    ordering = ["-etd", "-id"]

    def get_queryset(self):
        qs = SeaExportMBL.objects.filter(tenant=self.request.user.tenant).select_related(
            "job", "booking", "shipping_line", "vessel"
        ).annotate(hbl_count=Count("hbls", distinct=True))
        bid = self.request.query_params.get("booking")
        if bid:
            qs = qs.filter(booking_id=bid)
        return qs

    @action(detail=True, methods=["post"])
    def create_master_invoice(self, request, pk=None):
        mbl = self.get_object()
        ser = CreateSeaExportMasterInvoiceSerializer(data=request.data, context={"request": request})
        ser.is_valid(raise_exception=True)
        lines_in = ser.validated_data["lines"]
        hbl_lines = []
        for row in lines_in:
            hbl_lines.append(
                {
                    "hbl_id": row["hbl_id"],
                    "revenue_account_id": row["revenue_account"].pk,
                    "description": row.get("description") or "",
                    "amount": row["amount"],
                }
            )
        try:
            master, children = create_master_sea_export_invoice(
                tenant=request.user.tenant,
                user=request.user,
                mbl=mbl,
                customer_party=ser.validated_data["customer_party"],
                currency=ser.validated_data["currency"],
                exchange_rate=ser.validated_data["exchange_rate"],
                receivable_account=ser.validated_data["receivable_account"],
                document_date=ser.validated_data["document_date"],
                invoice_kind=ser.validated_data["invoice_kind"],
                hbl_lines=hbl_lines,
            )
        except ValueError as e:
            raise DRFValidationError(str(e)) from e

        total_children = sum(Decimal(str(row["amount"])) for row in hbl_lines)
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

    @action(
        detail=True,
        methods=["get"],
        permission_classes=[IsAuthenticated, SeaExportReadPermission],
    )
    def documents_bl_print(self, request, pk=None):
        mbl = self.get_object()
        payload = bl_print_payload(mbl)
        html = bl_print_html(payload)
        SeaExportDocumentLog.objects.create(
            tenant=request.user.tenant,
            kind=SeaExportDocumentKind.BL_PRINT,
            mbl=mbl,
            generated_by=request.user,
        )
        return Response({"payload": payload, "html": html})

    @action(
        detail=True,
        methods=["get"],
        permission_classes=[IsAuthenticated, SeaExportReadPermission],
    )
    def documents_manifest(self, request, pk=None):
        mbl = self.get_object()
        payload = manifest_payload(mbl)
        html = manifest_html(payload)
        SeaExportDocumentLog.objects.create(
            tenant=request.user.tenant,
            kind=SeaExportDocumentKind.MANIFEST,
            mbl=mbl,
            generated_by=request.user,
        )
        return Response({"payload": payload, "html": html})


class SeaExportHBLViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, SeaExportWritePermission]
    pagination_class = FoundationPagination
    serializer_class = SeaExportHBLSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["hbl_no", "job__job_no"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at", "-id"]

    def get_queryset(self):
        qs = SeaExportHBL.objects.filter(tenant=self.request.user.tenant).select_related(
            "mbl", "job", "shipper", "consignee", "notify_party"
        )
        mid = self.request.query_params.get("mbl")
        if mid:
            qs = qs.filter(mbl_id=mid)
        jid = self.request.query_params.get("job")
        if jid:
            qs = qs.filter(job_id=jid)
        return qs

    @action(
        detail=True,
        methods=["get"],
        permission_classes=[IsAuthenticated, SeaExportReadPermission],
    )
    def documents_shipment_details(self, request, pk=None):
        hbl = self.get_object()
        payload = shipment_details_payload(hbl)
        html = shipment_details_html(payload)
        SeaExportDocumentLog.objects.create(
            tenant=request.user.tenant,
            kind=SeaExportDocumentKind.SHIPMENT_DETAILS,
            hbl=hbl,
            generated_by=request.user,
        )
        return Response({"payload": payload, "html": html})


class SeaExportContainerViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, SeaExportWritePermission]
    pagination_class = FoundationPagination
    serializer_class = SeaExportContainerSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["container_no", "seal_no"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at", "-id"]

    def get_queryset(self):
        qs = SeaExportContainer.objects.filter(tenant=self.request.user.tenant).select_related("hbl__mbl", "job")
        hid = self.request.query_params.get("hbl")
        if hid:
            qs = qs.filter(hbl_id=hid)
        jid = self.request.query_params.get("job")
        if jid:
            qs = qs.filter(job_id=jid)
        return qs

    @action(detail=True, methods=["post"])
    def transition(self, request, pk=None):
        container = self.get_object()
        ser = SeaExportContainerTransitionSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            transition_container_status(container, ser.validated_data["status"])
        except DjangoValidationError as exc:
            detail = getattr(exc, "message_dict", None) or {"detail": exc.messages}
            raise DRFValidationError(detail) from exc
        container.refresh_from_db()
        return Response(SeaExportContainerSerializer(container, context={"request": request}).data)


class SeaExportLoadPlanViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, SeaExportWritePermission]
    pagination_class = FoundationPagination
    serializer_class = SeaExportLoadPlanSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["transaction_no", "voyage_no", "remarks", "mbl__mbl_no"]
    ordering_fields = ["sailing_date", "created_at"]
    ordering = ["-sailing_date", "-id"]

    def get_queryset(self):
        qs = SeaExportLoadPlan.objects.filter(tenant=self.request.user.tenant).select_related("vessel", "mbl")
        mid = self.request.query_params.get("mbl")
        if mid:
            qs = qs.filter(mbl_id=mid)
        return qs


class SeaExportLoadPlanLineViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, SeaExportWritePermission]
    pagination_class = FoundationPagination
    serializer_class = SeaExportLoadPlanLineSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["seal_no", "remarks", "container__container_no", "hbl__hbl_no"]
    ordering_fields = ["id"]
    ordering = ["id"]

    def get_queryset(self):
        qs = SeaExportLoadPlanLine.objects.filter(load_plan__tenant=self.request.user.tenant).select_related(
            "load_plan", "container", "booking", "hbl"
        )
        lid = self.request.query_params.get("load_plan")
        if lid:
            qs = qs.filter(load_plan_id=lid)
        return qs


class SeaExportPortViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, SeaExportWritePermission]
    pagination_class = FoundationPagination
    serializer_class = SeaExportPortSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["code", "name"]
    ordering = ["code"]

    def get_queryset(self):
        return SeaExportPort.objects.filter(tenant=self.request.user.tenant)


class SeaExportVesselViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, SeaExportWritePermission]
    pagination_class = FoundationPagination
    serializer_class = SeaExportVesselSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["name", "imo_number"]
    ordering = ["name"]

    def get_queryset(self):
        return SeaExportVessel.objects.filter(tenant=self.request.user.tenant)


class SeaExportReportsSummaryView(APIView):
    permission_classes = [IsAuthenticated, SeaExportReadPermission]

    def get(self, request):
        tenant = request.user.tenant
        data = {
            "booking_count": SeaExportBooking.objects.filter(tenant=tenant).count(),
            "mbl_count": SeaExportMBL.objects.filter(tenant=tenant).count(),
            "hbl_count": SeaExportHBL.objects.filter(tenant=tenant).count(),
            "container_count": SeaExportContainer.objects.filter(tenant=tenant).count(),
            "load_plan_count": SeaExportLoadPlan.objects.filter(tenant=tenant).count(),
        }
        return Response(data)
