"""Warehouse REST APIs."""

from __future__ import annotations

from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import DecimalField, Q, Sum, Value
from django.db.models.functions import Coalesce
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.foundation.serializers import JobSerializer
from apps.foundation.views import FoundationPagination
from apps.warehouse.models import (
    WarehouseAdjustment,
    WarehouseDamageLoss,
    WarehouseInward,
    WarehouseItem,
    WarehouseLocation,
    WarehouseMovement,
    WarehouseOutward,
    WarehouseStockBalance,
    WarehouseTransfer,
)
from apps.warehouse.permissions import WarehouseReadPermission, WarehouseWritePermission
from apps.warehouse.serializers import (
    WarehouseAdjustmentSerializer,
    WarehouseDamageLossSerializer,
    WarehouseInwardSerializer,
    WarehouseItemSerializer,
    WarehouseLocationSerializer,
    WarehouseMovementSerializer,
    WarehouseOutwardSerializer,
    WarehouseQuickJobSerializer,
    WarehouseStockBalanceSerializer,
    WarehouseTransferSerializer,
)
from apps.warehouse.services.stock import (
    apply_adjustment,
    apply_damage_loss,
    execute_transfer,
    post_inward,
    post_outward,
)


class WarehouseLocationViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, WarehouseWritePermission]
    pagination_class = FoundationPagination
    serializer_class = WarehouseLocationSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["location_code", "rack", "zone", "area"]
    ordering_fields = ["location_code", "created_at"]
    ordering = ["location_code"]

    def get_queryset(self):
        return WarehouseLocation.objects.filter(tenant=self.request.user.tenant)


class WarehouseItemViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, WarehouseWritePermission]
    pagination_class = FoundationPagination
    serializer_class = WarehouseItemSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["description", "sku", "job__job_no"]
    ordering_fields = ["sequence_no", "created_at"]
    ordering = ["job_id", "sequence_no"]

    def get_queryset(self):
        qs = WarehouseItem.objects.filter(tenant=self.request.user.tenant).select_related("job")
        jid = self.request.query_params.get("job")
        if jid:
            qs = qs.filter(job_id=jid)
        return qs


class WarehouseInwardViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, WarehouseWritePermission]
    pagination_class = FoundationPagination
    serializer_class = WarehouseInwardSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["inward_no", "bill_reference", "job__job_no"]
    ordering_fields = ["inward_date", "created_at"]
    ordering = ["-inward_date", "-id"]

    def get_queryset(self):
        qs = WarehouseInward.objects.filter(tenant=self.request.user.tenant).select_related("job").prefetch_related(
            "lines__warehouse_item",
            "lines__location",
        )
        jid = self.request.query_params.get("job")
        if jid:
            qs = qs.filter(job_id=jid)
        df = self.request.query_params.get("date_from")
        dt = self.request.query_params.get("date_to")
        if df:
            qs = qs.filter(inward_date__gte=df)
        if dt:
            qs = qs.filter(inward_date__lte=dt)
        st = self.request.query_params.get("status")
        if st:
            qs = qs.filter(status=st)
        lid = self.request.query_params.get("location")
        if lid:
            qs = qs.filter(lines__location_id=lid).distinct()
        return qs

    @action(detail=True, methods=["post"])
    def post_document(self, request, pk=None):
        inward = self.get_object()
        try:
            post_inward(inward=inward, user=request.user)
        except DjangoValidationError as exc:
            detail = getattr(exc, "message_dict", None) or {"detail": exc.messages}
            raise DRFValidationError(detail) from exc
        inward.refresh_from_db()
        return Response(WarehouseInwardSerializer(inward, context={"request": request}).data)


class WarehouseOutwardViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, WarehouseWritePermission]
    pagination_class = FoundationPagination
    serializer_class = WarehouseOutwardSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["outward_no", "job__job_no"]
    ordering_fields = ["outward_date", "created_at"]
    ordering = ["-outward_date", "-id"]

    def get_queryset(self):
        qs = WarehouseOutward.objects.filter(tenant=self.request.user.tenant).select_related("job").prefetch_related(
            "lines__warehouse_item",
            "lines__location",
        )
        jid = self.request.query_params.get("job")
        if jid:
            qs = qs.filter(job_id=jid)
        df = self.request.query_params.get("date_from")
        dt = self.request.query_params.get("date_to")
        if df:
            qs = qs.filter(outward_date__gte=df)
        if dt:
            qs = qs.filter(outward_date__lte=dt)
        st = self.request.query_params.get("status")
        if st:
            qs = qs.filter(status=st)
        lid = self.request.query_params.get("location")
        if lid:
            qs = qs.filter(lines__location_id=lid).distinct()
        return qs

    @action(detail=True, methods=["post"])
    def post_document(self, request, pk=None):
        outward = self.get_object()
        try:
            post_outward(outward=outward, user=request.user)
        except DjangoValidationError as exc:
            detail = getattr(exc, "message_dict", None) or {"detail": exc.messages}
            raise DRFValidationError(detail) from exc
        outward.refresh_from_db()
        return Response(WarehouseOutwardSerializer(outward, context={"request": request}).data)


class WarehouseTransferViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    permission_classes = [IsAuthenticated, WarehouseWritePermission]
    pagination_class = FoundationPagination
    serializer_class = WarehouseTransferSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["reference_no", "job__job_no", "warehouse_item__description", "warehouse_item__sku"]
    ordering_fields = ["transfer_date", "id"]
    ordering = ["-transfer_date", "-id"]

    def get_queryset(self):
        qs = WarehouseTransfer.objects.filter(tenant=self.request.user.tenant).select_related(
            "job",
            "warehouse_item",
            "from_location",
            "to_location",
        )
        jid = self.request.query_params.get("job")
        if jid:
            qs = qs.filter(job_id=jid)
        df = self.request.query_params.get("date_from")
        dt = self.request.query_params.get("date_to")
        if df:
            qs = qs.filter(transfer_date__gte=df)
        if dt:
            qs = qs.filter(transfer_date__lte=dt)
        return qs

    def perform_create(self, serializer):
        obj = serializer.save()
        try:
            execute_transfer(transfer=obj)
        except DjangoValidationError as exc:
            obj.delete()
            detail = getattr(exc, "message_dict", None) or {"detail": exc.messages}
            raise DRFValidationError(detail) from exc


class WarehouseDamageLossViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    permission_classes = [IsAuthenticated, WarehouseWritePermission]
    pagination_class = FoundationPagination
    serializer_class = WarehouseDamageLossSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["remarks", "job__job_no", "warehouse_item__description", "warehouse_item__sku"]
    ordering_fields = ["recorded_date", "id"]
    ordering = ["-recorded_date", "-id"]

    def get_queryset(self):
        qs = WarehouseDamageLoss.objects.filter(tenant=self.request.user.tenant).select_related(
            "job",
            "warehouse_item",
            "location",
        )
        jid = self.request.query_params.get("job")
        if jid:
            qs = qs.filter(job_id=jid)
        df = self.request.query_params.get("date_from")
        dt = self.request.query_params.get("date_to")
        if df:
            qs = qs.filter(recorded_date__gte=df)
        if dt:
            qs = qs.filter(recorded_date__lte=dt)
        return qs

    def perform_create(self, serializer):
        obj = serializer.save()
        try:
            apply_damage_loss(record=obj, user=self.request.user)
        except DjangoValidationError as exc:
            obj.delete()
            detail = getattr(exc, "message_dict", None) or {"detail": exc.messages}
            raise DRFValidationError(detail) from exc


class WarehouseAdjustmentViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    permission_classes = [IsAuthenticated, WarehouseWritePermission]
    pagination_class = FoundationPagination
    serializer_class = WarehouseAdjustmentSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["reason", "job__job_no", "warehouse_item__description", "warehouse_item__sku"]
    ordering_fields = ["adjustment_date", "id"]
    ordering = ["-adjustment_date", "-id"]

    def get_queryset(self):
        qs = WarehouseAdjustment.objects.filter(tenant=self.request.user.tenant).select_related(
            "job",
            "warehouse_item",
            "location",
        )
        jid = self.request.query_params.get("job")
        if jid:
            qs = qs.filter(job_id=jid)
        df = self.request.query_params.get("date_from")
        dt = self.request.query_params.get("date_to")
        if df:
            qs = qs.filter(adjustment_date__gte=df)
        if dt:
            qs = qs.filter(adjustment_date__lte=dt)
        return qs

    def perform_create(self, serializer):
        obj = serializer.save()
        try:
            apply_adjustment(adjustment=obj, user=self.request.user)
        except DjangoValidationError as exc:
            obj.delete()
            detail = getattr(exc, "message_dict", None) or {"detail": exc.messages}
            raise DRFValidationError(detail) from exc


class WarehouseStockBalanceViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    permission_classes = [IsAuthenticated, WarehouseWritePermission]
    pagination_class = FoundationPagination
    serializer_class = WarehouseStockBalanceSerializer
    filter_backends = [OrderingFilter, SearchFilter]
    search_fields = ["job__job_no", "warehouse_item__description", "location__location_code"]
    ordering_fields = ["quantity_total", "updated_at"]
    ordering = ["job_id", "warehouse_item_id", "location_id"]

    def get_queryset(self):
        qs = WarehouseStockBalance.objects.filter(tenant=self.request.user.tenant).select_related(
            "job",
            "warehouse_item",
            "location",
        )
        jid = self.request.query_params.get("job")
        if jid:
            qs = qs.filter(job_id=jid)
        iid = self.request.query_params.get("warehouse_item")
        if iid:
            qs = qs.filter(warehouse_item_id=iid)
        lid = self.request.query_params.get("location")
        if lid:
            qs = qs.filter(location_id=lid)
        df = self.request.query_params.get("date_from")
        dt = self.request.query_params.get("date_to")
        if df:
            qs = qs.filter(updated_at__date__gte=df)
        if dt:
            qs = qs.filter(updated_at__date__lte=dt)
        return qs


class WarehouseMovementViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    permission_classes = [IsAuthenticated, WarehouseWritePermission]
    pagination_class = FoundationPagination
    serializer_class = WarehouseMovementSerializer
    filter_backends = [OrderingFilter, SearchFilter]
    search_fields = ["job__job_no", "notes"]
    ordering_fields = ["created_at", "id"]
    ordering = ["-created_at", "-id"]

    def get_queryset(self):
        qs = WarehouseMovement.objects.filter(tenant=self.request.user.tenant).select_related(
            "job",
            "warehouse_item",
            "location_from",
            "location_to",
        )
        jid = self.request.query_params.get("job")
        if jid:
            qs = qs.filter(job_id=jid)
        iid = self.request.query_params.get("warehouse_item")
        if iid:
            qs = qs.filter(warehouse_item_id=iid)
        lid = self.request.query_params.get("location")
        if lid:
            qs = qs.filter(Q(location_from_id=lid) | Q(location_to_id=lid))
        kind = self.request.query_params.get("kind")
        if kind:
            qs = qs.filter(kind=kind)
        df = self.request.query_params.get("date_from")
        dt = self.request.query_params.get("date_to")
        if df:
            qs = qs.filter(created_at__date__gte=df)
        if dt:
            qs = qs.filter(created_at__date__lte=dt)
        return qs


class WarehouseStockReportView(APIView):
    permission_classes = [IsAuthenticated, WarehouseReadPermission]

    def get(self, request):
        qs = WarehouseStockBalance.objects.filter(tenant=request.user.tenant).select_related(
            "job",
            "warehouse_item",
            "location",
        )
        jid = request.query_params.get("job")
        if jid:
            qs = qs.filter(job_id=jid)
        iid = request.query_params.get("warehouse_item")
        if iid:
            qs = qs.filter(warehouse_item_id=iid)
        lid = request.query_params.get("location")
        if lid:
            qs = qs.filter(location_id=lid)

        dec_out = DecimalField(max_digits=24, decimal_places=4)
        zero = Value(Decimal("0"))
        totals = qs.aggregate(
            sum_total=Coalesce(Sum("quantity_total"), zero, output_field=dec_out),
            sum_available=Coalesce(Sum("quantity_available"), zero, output_field=dec_out),
            sum_remaining=Coalesce(Sum("quantity_remaining"), zero, output_field=dec_out),
        )

        ser = WarehouseStockBalanceSerializer(qs.order_by("job_id", "warehouse_item_id", "location_id"), many=True)
        return Response(
            {
                "balances": ser.data,
                "totals": {
                    "quantity_total": str(totals["sum_total"]),
                    "quantity_available": str(totals["sum_available"]),
                    "quantity_remaining": str(totals["sum_remaining"]),
                },
            }
        )


class WarehouseMovementReportView(APIView):
    permission_classes = [IsAuthenticated, WarehouseReadPermission]

    def get(self, request):
        qs = WarehouseMovement.objects.filter(tenant=request.user.tenant).select_related(
            "job",
            "warehouse_item",
            "location_from",
            "location_to",
        )
        jid = request.query_params.get("job")
        if jid:
            qs = qs.filter(job_id=jid)
        iid = request.query_params.get("warehouse_item")
        if iid:
            qs = qs.filter(warehouse_item_id=iid)
        lid = request.query_params.get("location")
        if lid:
            qs = qs.filter(Q(location_from_id=lid) | Q(location_to_id=lid))
        kind = request.query_params.get("kind")
        if kind:
            qs = qs.filter(kind=kind)
        df = request.query_params.get("date_from")
        dt = request.query_params.get("date_to")
        if df:
            qs = qs.filter(created_at__date__gte=df)
        if dt:
            qs = qs.filter(created_at__date__lte=dt)

        page_size = min(int(request.query_params.get("page_size", 100)), 500)
        page = int(request.query_params.get("page", 1))
        start = (page - 1) * page_size
        total = qs.count()
        chunk = qs.order_by("-created_at", "-id")[start : start + page_size]
        return Response(
            {
                "count": total,
                "results": WarehouseMovementSerializer(chunk, many=True).data,
            }
        )


class WarehouseQuickJobView(APIView):
    permission_classes = [IsAuthenticated, WarehouseWritePermission]

    def post(self, request):
        ser = WarehouseQuickJobSerializer(data=request.data, context={"request": request})
        ser.is_valid(raise_exception=True)
        job = ser.save()
        return Response(JobSerializer(job, context={"request": request}).data, status=201)
