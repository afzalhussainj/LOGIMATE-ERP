"""REST APIs for Air Import module."""

from __future__ import annotations

from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.air_import.models import (
    AirImportAmendment,
    AirImportDeliveryOrder,
    AirImportDeliveryOrderStatus,
    AirImportDocumentSequenceKind,
    AirImportHAWB,
    AirImportHAWBStatus,
    AirImportMAWB,
    AirImportStatusHistory,
)
from apps.air_import.permissions import AirImportReadPermission, AirImportWritePermission
from apps.air_import.serializers import (
    AirImportAmendmentSerializer,
    AirImportDeliveryOrderSerializer,
    AirImportHAWBSerializer,
    AirImportHAWBTransitionSerializer,
    AirImportMAWBSerializer,
    AirImportStatusHistorySerializer,
)
from apps.air_import.services.documents import (
    amendment_html,
    amendment_payload,
    build_manifest_payload,
    delivery_order_html,
    delivery_order_payload,
    manifest_html,
)
from apps.air_import.services.jobs import sync_job_status_from_hawb_status
from apps.air_import.services.numbers import generate_document_no
from apps.foundation.views import FoundationPagination


class AirImportMAWBViewSet(viewsets.ModelViewSet):
    """MAWB CRUD + manifest (live cargo list)."""

    permission_classes = [IsAuthenticated, AirImportWritePermission]
    pagination_class = FoundationPagination
    serializer_class = AirImportMAWBSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["mawb_no", "flight_no", "origin", "destination"]
    ordering_fields = ["arrival_date", "created_at", "mawb_no"]
    ordering = ["-arrival_date", "-id"]

    def get_queryset(self):
        qs = AirImportMAWB.objects.filter(tenant=self.request.user.tenant).annotate(
            hawb_count=Count("hawbs", distinct=True)
        )
        airline = self.request.query_params.get("airline")
        if airline:
            qs = qs.filter(airline_id=airline)
        return qs

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated, AirImportReadPermission])
    def manifest(self, request, pk=None):
        mawb = self.get_object()
        payload = build_manifest_payload(mawb)
        return Response({"manifest": payload, "html": manifest_html(payload)})


class AirImportHAWBViewSet(viewsets.ModelViewSet):
    """HAWB CRUD under tenant (links MAWB + auto job)."""

    permission_classes = [IsAuthenticated, AirImportWritePermission]
    pagination_class = FoundationPagination
    serializer_class = AirImportHAWBSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["hawb_no", "job__job_no"]
    ordering_fields = ["hawb_no", "created_at", "status"]
    ordering = ["-created_at", "-id"]

    def get_queryset(self):
        qs = AirImportHAWB.objects.filter(tenant=self.request.user.tenant).select_related(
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

    @action(detail=True, methods=["post"])
    def transition(self, request, pk=None):
        hawb = self.get_object()
        ser = AirImportHAWBTransitionSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        new_status = ser.validated_data["status"]
        note = ser.validated_data.get("note") or ""

        order_flow = [
            AirImportHAWBStatus.CREATED,
            AirImportHAWBStatus.ARRIVED,
            AirImportHAWBStatus.DELIVERED,
        ]
        old_status = hawb.status
        if new_status == old_status:
            return Response(AirImportHAWBSerializer(hawb, context={"request": request}).data)
        try:
            old_i = order_flow.index(old_status)
            new_i = order_flow.index(new_status)
        except ValueError:
            raise ValidationError({"status": "Invalid status value."})
        if new_i < old_i:
            raise ValidationError({"status": "Cannot move backwards in the lifecycle."})

        from django.db import transaction

        with transaction.atomic():
            hawb.status = new_status
            hawb.save(update_fields=["status", "updated_at"])
            AirImportStatusHistory.objects.create(
                hawb=hawb,
                from_status=old_status,
                to_status=new_status,
                changed_by=request.user,
                note=note[:512],
            )
            sync_job_status_from_hawb_status(job=hawb.job, hawb_status=new_status)

        return Response(AirImportHAWBSerializer(hawb, context={"request": request}).data)

    @action(
        detail=True,
        methods=["get"],
        permission_classes=[IsAuthenticated, AirImportReadPermission],
        url_path="status-history",
    )
    def status_history(self, request, pk=None):
        hawb = self.get_object()
        qs = AirImportStatusHistory.objects.filter(hawb=hawb).order_by("-created_at")
        page = self.paginate_queryset(qs)
        ser = AirImportStatusHistorySerializer(page or qs, many=True)
        if page is not None:
            return self.get_paginated_response(ser.data)
        return Response({"results": ser.data})

    @action(detail=True, methods=["post"])
    def generate_delivery_order(self, request, pk=None):
        hawb = self.get_object()
        instructions = (request.data.get("delivery_instructions") or "")[:4000]
        do_no = generate_document_no(
            tenant=request.user.tenant,
            kind=AirImportDocumentSequenceKind.DELIVERY_ORDER.value,
            prefix="DO",
        )
        do = AirImportDeliveryOrder.objects.create(
            tenant=request.user.tenant,
            hawb=hawb,
            do_number=do_no,
            delivery_instructions=instructions,
            status=AirImportDeliveryOrderStatus.DRAFT,
            created_by=request.user,
        )
        payload = delivery_order_payload(do)
        return Response(
            {
                "delivery_order": AirImportDeliveryOrderSerializer(do, context={"request": request}).data,
                "payload": payload,
                "html": delivery_order_html(payload),
            },
            status=status.HTTP_201_CREATED,
        )


class AirImportDeliveryOrderViewSet(viewsets.ModelViewSet):
    """Delivery orders — issue updates HAWB / job status when marked issued."""

    permission_classes = [IsAuthenticated, AirImportWritePermission]
    pagination_class = FoundationPagination
    serializer_class = AirImportDeliveryOrderSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["do_number"]
    ordering = ["-created_at"]

    def get_queryset(self):
        qs = AirImportDeliveryOrder.objects.filter(tenant=self.request.user.tenant).select_related(
            "hawb", "hawb__job", "hawb__mawb"
        )
        hawb_id = self.request.query_params.get("hawb")
        if hawb_id:
            qs = qs.filter(hawb_id=hawb_id)
        return qs

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.user.tenant, created_by=self.request.user)

    def perform_update(self, serializer):
        prev_status = serializer.instance.status
        serializer.save()
        instance = serializer.instance
        if prev_status != AirImportDeliveryOrderStatus.ISSUED and instance.status == AirImportDeliveryOrderStatus.ISSUED:
            instance.issued_at = timezone.now()
            instance.save(update_fields=["issued_at", "updated_at"])
            hawb = instance.hawb
            if hawb.status != AirImportHAWBStatus.DELIVERED:
                old = hawb.status
                hawb.status = AirImportHAWBStatus.DELIVERED
                hawb.save(update_fields=["status", "updated_at"])
                AirImportStatusHistory.objects.create(
                    hawb=hawb,
                    from_status=old,
                    to_status=AirImportHAWBStatus.DELIVERED,
                    changed_by=self.request.user,
                    note="Marked delivered via delivery order issue",
                )
                sync_job_status_from_hawb_status(job=hawb.job, hawb_status=hawb.status)

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated, AirImportReadPermission])
    def print_payload(self, request, pk=None):
        do = self.get_object()
        payload = delivery_order_payload(do)
        return Response({"payload": payload, "html": delivery_order_html(payload)})


class AirImportAmendmentViewSet(viewsets.ModelViewSet):
    """Amendment letters — each create row is history; list filtered by MAWB/HAWB."""

    permission_classes = [IsAuthenticated, AirImportWritePermission]
    pagination_class = FoundationPagination
    serializer_class = AirImportAmendmentSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["amendment_no", "subject"]
    ordering = ["-created_at"]

    def get_queryset(self):
        qs = AirImportAmendment.objects.filter(tenant=self.request.user.tenant).select_related(
            "mawb", "hawb"
        )
        mawb_id = self.request.query_params.get("mawb")
        hawb_id = self.request.query_params.get("hawb")
        if mawb_id:
            qs = qs.filter(Q(mawb_id=mawb_id) | Q(hawb__mawb_id=mawb_id))
        if hawb_id:
            qs = qs.filter(hawb_id=hawb_id)
        return qs

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated, AirImportReadPermission])
    def print_payload(self, request, pk=None):
        am = self.get_object()
        return Response({"payload": amendment_payload(am), "html": amendment_html(am)})
