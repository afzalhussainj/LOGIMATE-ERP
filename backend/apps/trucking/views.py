"""Trucking REST APIs."""

from __future__ import annotations

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Count
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.foundation.serializers import JobSerializer
from apps.foundation.views import FoundationPagination
from apps.trucking.models import (
    TruckingContainer,
    TruckingDeliveryConfirmation,
    TruckingDriver,
    TruckingTrip,
    TruckingVehicle,
)
from apps.trucking.permissions import TruckingReadPermission, TruckingWritePermission
from apps.trucking.serializers import (
    TruckingContainerSerializer,
    TruckingDeliveryConfirmationSerializer,
    TruckingDriverSerializer,
    TruckingQuickJobSerializer,
    TruckingTripSerializer,
    TruckingTripTransitionSerializer,
    TruckingVehicleSerializer,
)
from apps.reporting.models import TenantAuditAction
from apps.reporting.services.tenant_audit import record_tenant_audit
from apps.trucking.services.status import apply_transition


class TruckingVehicleViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, TruckingWritePermission]
    pagination_class = FoundationPagination
    serializer_class = TruckingVehicleSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["truck_no", "vehicle_type"]
    ordering_fields = ["truck_no", "created_at"]
    ordering = ["truck_no"]

    def get_queryset(self):
        return TruckingVehicle.objects.filter(tenant=self.request.user.tenant)


class TruckingDriverViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, TruckingWritePermission]
    pagination_class = FoundationPagination
    serializer_class = TruckingDriverSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["full_name", "phone"]
    ordering_fields = ["full_name", "created_at"]
    ordering = ["full_name"]

    def get_queryset(self):
        return TruckingDriver.objects.filter(tenant=self.request.user.tenant)


class TruckingContainerViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, TruckingWritePermission]
    pagination_class = FoundationPagination
    serializer_class = TruckingContainerSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["container_no", "job__job_no", "notes"]
    ordering_fields = ["container_no", "created_at"]
    ordering = ["-created_at", "-id"]

    def get_queryset(self):
        qs = TruckingContainer.objects.filter(tenant=self.request.user.tenant).select_related("job")
        jid = self.request.query_params.get("job")
        if jid:
            qs = qs.filter(job_id=jid)
        cno = self.request.query_params.get("container_no")
        if cno:
            qs = qs.filter(container_no__icontains=cno)
        return qs


class TruckingTripViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, TruckingWritePermission]
    pagination_class = FoundationPagination
    serializer_class = TruckingTripSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["trip_no", "pickup_location", "delivery_location", "notes"]
    ordering_fields = ["planned_dispatch_at", "created_at", "trip_no"]
    ordering = ["-planned_dispatch_at", "-created_at", "-id"]

    def get_queryset(self):
        qs = (
            TruckingTrip.objects.filter(tenant=self.request.user.tenant)
            .select_related(
                "trucking_container",
                "trucking_container__job",
                "customer_party",
                "vehicle",
                "driver",
            )
            .prefetch_related("status_history")
        )
        jid = self.request.query_params.get("job")
        if jid:
            qs = qs.filter(trucking_container__job_id=jid)
        cid = self.request.query_params.get("trucking_container")
        if cid:
            qs = qs.filter(trucking_container_id=cid)
        dr = self.request.query_params.get("driver")
        if dr:
            qs = qs.filter(driver_id=dr)
        st = self.request.query_params.get("status")
        if st:
            qs = qs.filter(status=st)
        df = self.request.query_params.get("date_from")
        dt = self.request.query_params.get("date_to")
        if df:
            qs = qs.filter(planned_dispatch_at__date__gte=df)
        if dt:
            qs = qs.filter(planned_dispatch_at__date__lte=dt)
        return qs

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["include_history"] = self.action == "retrieve"
        return ctx

    @action(detail=True, methods=["post"])
    def transition(self, request, pk=None):
        trip = self.get_object()
        ser = TruckingTripTransitionSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        old_status = trip.status
        try:
            apply_transition(
                trip=trip,
                new_status=ser.validated_data["to_status"],
                user=request.user,
                note=ser.validated_data.get("note") or "",
            )
        except DjangoValidationError as exc:
            detail = getattr(exc, "message_dict", None) or {"detail": exc.messages}
            raise DRFValidationError(detail=detail) from exc
        trip.refresh_from_db()
        record_tenant_audit(
            tenant_id=trip.tenant_id,
            user=request.user,
            action=TenantAuditAction.STATUS_CHANGE,
            module="trucking",
            entity_type="TruckingTrip",
            entity_id=trip.id,
            summary=f"{trip.trip_no}: {old_status} → {trip.status}",
            payload_before={"status": old_status},
            payload_after={"status": trip.status},
        )
        return Response(
            TruckingTripSerializer(trip, context={"request": request, "include_history": True}).data
        )


class TruckingDeliveryConfirmationViewSet(mixins.CreateModelMixin, mixins.RetrieveModelMixin, mixins.UpdateModelMixin, viewsets.GenericViewSet):
    permission_classes = [IsAuthenticated, TruckingWritePermission]
    serializer_class = TruckingDeliveryConfirmationSerializer
    lookup_field = "trip_id"
    lookup_url_kwarg = "trip_id"

    def get_queryset(self):
        return TruckingDeliveryConfirmation.objects.filter(trip__tenant=self.request.user.tenant).select_related("trip")

    def perform_create(self, serializer):
        trip = serializer.validated_data["trip"]
        if TruckingDeliveryConfirmation.objects.filter(trip=trip).exists():
            raise DRFValidationError({"trip": "Delivery confirmation already exists for this trip."})
        serializer.save()


class TruckingReportView(APIView):
    permission_classes = [IsAuthenticated, TruckingReadPermission]

    def get(self, request):
        qs = TruckingTrip.objects.filter(tenant=request.user.tenant)
        jid = request.query_params.get("job")
        if jid:
            qs = qs.filter(trucking_container__job_id=jid)
        tc = request.query_params.get("trucking_container")
        if tc:
            qs = qs.filter(trucking_container_id=tc)
        dr = request.query_params.get("driver")
        if dr:
            qs = qs.filter(driver_id=dr)
        df = request.query_params.get("date_from")
        dt = request.query_params.get("date_to")
        if df:
            qs = qs.filter(planned_dispatch_at__date__gte=df)
        if dt:
            qs = qs.filter(planned_dispatch_at__date__lte=dt)

        by_status = dict(qs.values("status").annotate(c=Count("id")).values_list("status", "c"))
        return Response(
            {
                "trip_counts_by_status": by_status,
                "total_trips": qs.count(),
            }
        )


class TruckingQuickJobView(APIView):
    permission_classes = [IsAuthenticated, TruckingWritePermission]

    def post(self, request):
        ser = TruckingQuickJobSerializer(data=request.data, context={"request": request})
        ser.is_valid(raise_exception=True)
        job = ser.save()
        return Response(JobSerializer(job, context={"request": request}).data, status=201)
