"""REST APIs for Sea Import module."""

from __future__ import annotations

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.foundation.views import FoundationPagination
from apps.sea_import.models import (
    SeaImportBooking,
    SeaImportContainer,
    SeaImportDeliveryOrder,
    SeaImportDeliveryOrderStatus,
    SeaImportDemurrageDetention,
    SeaImportHBL,
    SeaImportMBL,
    SeaImportPort,
    SeaImportVessel,
)
from apps.sea_import.permissions import SeaImportReadPermission, SeaImportWritePermission
from apps.sea_import.serializers import (
    SeaImportBookingAdvanceWorkflowSerializer,
    SeaImportBookingSerializer,
    SeaImportContainerSerializer,
    SeaImportContainerStatusHistorySerializer,
    SeaImportContainerTransitionSerializer,
    SeaImportDeliveryOrderSerializer,
    SeaImportDemurrageDetentionSerializer,
    SeaImportHBLSerializer,
    SeaImportMBLSerializer,
    SeaImportPortSerializer,
    SeaImportVesselSerializer,
)
from apps.sea_import.services.container_status import transition_container_status
from apps.sea_import.services.delivery_order import delivery_order_html, delivery_order_payload
from apps.sea_import.services.demurrage import apply_calculation_to_record
from apps.sea_import.services.workflow import advance_booking_workflow


class SeaImportBookingViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, SeaImportWritePermission]
    pagination_class = FoundationPagination
    serializer_class = SeaImportBookingSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["booking_no", "job__job_no", "customer__display_name"]
    ordering_fields = ["booking_date", "created_at", "booking_no"]
    ordering = ["-booking_date", "-id"]

    def get_queryset(self):
        qs = SeaImportBooking.objects.filter(tenant=self.request.user.tenant).select_related(
            "customer", "job", "branch"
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
        jid = self.request.query_params.get("job")
        if jid:
            qs = qs.filter(job_id=jid)
        return qs

    @action(detail=True, methods=["post"])
    def advance_workflow(self, request, pk=None):
        booking = self.get_object()
        ser = SeaImportBookingAdvanceWorkflowSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            advance_booking_workflow(booking)
        except DjangoValidationError as exc:
            detail = getattr(exc, "message_dict", None) or {"detail": exc.messages}
            raise DRFValidationError(detail) from exc
        booking.refresh_from_db()
        return Response(SeaImportBookingSerializer(booking, context={"request": request}).data)


class SeaImportMBLViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, SeaImportWritePermission]
    pagination_class = FoundationPagination
    serializer_class = SeaImportMBLSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["mbl_no", "voyage_no", "booking__booking_no"]
    ordering_fields = ["eta", "etd", "created_at", "mbl_no"]
    ordering = ["-eta", "-id"]

    def get_queryset(self):
        qs = SeaImportMBL.objects.filter(tenant=self.request.user.tenant).select_related(
            "booking__job",
            "shipping_line",
            "vessel",
            "pol",
            "pod",
        )
        bid = self.request.query_params.get("booking")
        if bid:
            qs = qs.filter(booking_id=bid)
        jid = self.request.query_params.get("job")
        if jid:
            qs = qs.filter(booking__job_id=jid)
        return qs


class SeaImportHBLViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, SeaImportWritePermission]
    pagination_class = FoundationPagination
    serializer_class = SeaImportHBLSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["hbl_no", "job__job_no", "consignee__display_name"]
    ordering_fields = ["created_at", "hbl_no"]
    ordering = ["-created_at", "-id"]

    def get_queryset(self):
        qs = SeaImportHBL.objects.filter(tenant=self.request.user.tenant).select_related(
            "mbl__booking__job",
            "job",
            "shipper",
            "consignee",
        )
        mid = self.request.query_params.get("mbl")
        if mid:
            qs = qs.filter(mbl_id=mid)
        jid = self.request.query_params.get("job")
        if jid:
            qs = qs.filter(job_id=jid)
        cid = self.request.query_params.get("customer")
        if cid:
            qs = qs.filter(Q(mbl__booking__customer_id=cid) | Q(consignee_id=cid))
        return qs


class SeaImportContainerViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, SeaImportWritePermission]
    pagination_class = FoundationPagination
    serializer_class = SeaImportContainerSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["container_no", "seal_no"]
    ordering_fields = ["created_at", "container_no"]
    ordering = ["-created_at", "-id"]

    def get_queryset(self):
        qs = SeaImportContainer.objects.filter(tenant=self.request.user.tenant).select_related(
            "hbl__mbl",
            "job",
        )
        jid = self.request.query_params.get("job")
        if jid:
            qs = qs.filter(job_id=jid)
        hid = self.request.query_params.get("hbl")
        if hid:
            qs = qs.filter(hbl_id=hid)
        st = self.request.query_params.get("status")
        if st:
            qs = qs.filter(status=st)
        return qs

    @action(detail=True, methods=["post"])
    def transition(self, request, pk=None):
        container = self.get_object()
        ser = SeaImportContainerTransitionSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            transition_container_status(
                container=container,
                to_status=ser.validated_data["status"],
                user=request.user,
                note=ser.validated_data.get("note") or "",
            )
        except DjangoValidationError as exc:
            detail = getattr(exc, "message_dict", None) or {"detail": exc.messages}
            raise DRFValidationError(detail) from exc
        container.refresh_from_db()
        return Response(SeaImportContainerSerializer(container, context={"request": request}).data)

    @action(
        detail=True,
        methods=["get"],
        permission_classes=[IsAuthenticated, SeaImportReadPermission],
    )
    def status_history(self, request, pk=None):
        container = self.get_object()
        hist = container.status_history.all()[:200]
        return Response(SeaImportContainerStatusHistorySerializer(hist, many=True).data)


class SeaImportDemurrageDetentionViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, SeaImportWritePermission]
    pagination_class = FoundationPagination
    serializer_class = SeaImportDemurrageDetentionSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["notes", "container__container_no", "job__job_no"]
    ordering_fields = ["period_start", "created_at"]
    ordering = ["-period_start", "-id"]

    def get_queryset(self):
        qs = SeaImportDemurrageDetention.objects.filter(tenant=self.request.user.tenant).select_related(
            "job",
            "container",
            "vendor_party",
        )
        jid = self.request.query_params.get("job")
        if jid:
            qs = qs.filter(job_id=jid)
        cid = self.request.query_params.get("container")
        if cid:
            qs = qs.filter(container_id=cid)
        return qs

    @action(detail=True, methods=["post"])
    def calculate(self, request, pk=None):
        row = self.get_object()
        apply_calculation_to_record(row)
        row.refresh_from_db()
        return Response(SeaImportDemurrageDetentionSerializer(row, context={"request": request}).data)


class SeaImportDeliveryOrderViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, SeaImportWritePermission]
    pagination_class = FoundationPagination
    serializer_class = SeaImportDeliveryOrderSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["do_number", "hbl__hbl_no"]
    ordering_fields = ["created_at", "do_number"]
    ordering = ["-created_at", "-id"]

    def get_queryset(self):
        qs = SeaImportDeliveryOrder.objects.filter(tenant=self.request.user.tenant).select_related(
            "hbl",
            "consignee",
            "created_by",
        )
        hid = self.request.query_params.get("hbl")
        if hid:
            qs = qs.filter(hbl_id=hid)
        jid = self.request.query_params.get("job")
        if jid:
            qs = qs.filter(hbl__job_id=jid)
        return qs

    @action(detail=True, methods=["post"])
    def issue(self, request, pk=None):
        do = self.get_object()
        if do.status != SeaImportDeliveryOrderStatus.DRAFT:
            raise DRFValidationError({"status": "Only draft delivery orders can be issued."})
        do.status = SeaImportDeliveryOrderStatus.ISSUED
        do.issued_at = timezone.now()
        do.save(update_fields=["status", "issued_at", "updated_at"])
        return Response(SeaImportDeliveryOrderSerializer(do, context={"request": request}).data)

    @action(
        detail=True,
        methods=["get"],
        permission_classes=[IsAuthenticated, SeaImportReadPermission],
    )
    def print_html(self, request, pk=None):
        do = self.get_object()
        hbl = do.hbl
        payload = delivery_order_payload(
            hbl=hbl,
            do_number=do.do_number,
            instructions=do.release_instructions,
        )
        return Response({"payload": payload, "html": delivery_order_html(payload)})


class SeaImportPortViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, SeaImportWritePermission]
    pagination_class = FoundationPagination
    serializer_class = SeaImportPortSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["code", "name"]
    ordering_fields = ["code", "name"]
    ordering = ["code"]

    def get_queryset(self):
        return SeaImportPort.objects.filter(tenant=self.request.user.tenant)


class SeaImportVesselViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, SeaImportWritePermission]
    pagination_class = FoundationPagination
    serializer_class = SeaImportVesselSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["name", "imo_number"]
    ordering_fields = ["name"]
    ordering = ["name"]

    def get_queryset(self):
        return SeaImportVessel.objects.filter(tenant=self.request.user.tenant)


class SeaImportReportsSummaryView(APIView):
    permission_classes = [IsAuthenticated, SeaImportReadPermission]

    def get(self, request):
        tenant = request.user.tenant
        bookings = SeaImportBooking.objects.filter(tenant=tenant)
        containers = SeaImportContainer.objects.filter(tenant=tenant)
        data = {
            "booking_count": bookings.count(),
            "mbl_count": SeaImportMBL.objects.filter(tenant=tenant).count(),
            "hbl_count": SeaImportHBL.objects.filter(tenant=tenant).count(),
            "container_count": containers.count(),
            "containers_by_status": dict(
                containers.values("status").annotate(c=Count("id")).values_list("status", "c")
            ),
            "open_delivery_orders": SeaImportDeliveryOrder.objects.filter(
                tenant=tenant,
                status=SeaImportDeliveryOrderStatus.DRAFT,
            ).count(),
        }
        return Response(data)
