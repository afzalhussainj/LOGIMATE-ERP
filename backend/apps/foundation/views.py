"""ViewSets for foundation domain."""

from __future__ import annotations

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.foundation.models import (
    Branch,
    Currency,
    ExchangeRate,
    Job,
    JobStatus,
    JobStatusHistory,
    Party,
)
from apps.foundation.permissions import (
    CurrenciesPermission,
    JobsPermission,
    JobsReadPermission,
    PartiesPermission,
)
from apps.foundation.serializers import (
    BranchSerializer,
    CurrencySerializer,
    ExchangeRateSerializer,
    JobListSerializer,
    JobSerializer,
    JobStatusHistorySerializer,
    JobStatusTransitionSerializer,
    PartySerializer,
)
from apps.foundation.services.job_status import transition_job_status
from apps.foundation.services.profitability import calculate_job_profitability


class FoundationPagination(PageNumberPagination):
    page_size = 50
    page_size_query_param = "page_size"
    max_page_size = 200


class BranchViewSet(viewsets.ModelViewSet):
    """Branches — tenant-scoped (same RBAC as master party data)."""

    serializer_class = BranchSerializer
    permission_classes = [IsAuthenticated, PartiesPermission]
    pagination_class = FoundationPagination
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["code", "name", "city"]
    ordering_fields = ["code", "name", "created_at"]
    ordering = ["code"]

    def get_queryset(self):
        tenant = self.request.user.tenant
        qs = Branch.objects.filter(tenant=tenant)
        if self.request.query_params.get("include_inactive") != "true":
            qs = qs.filter(is_active=True)
        return qs


class CurrencyViewSet(viewsets.ModelViewSet):
    serializer_class = CurrencySerializer
    permission_classes = [IsAuthenticated, CurrenciesPermission]
    pagination_class = FoundationPagination
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["code", "name"]
    ordering_fields = ["code", "name", "created_at"]
    ordering = ["code"]

    def get_queryset(self):
        tenant = self.request.user.tenant
        qs = Currency.objects.filter(tenant=tenant)
        if self.request.query_params.get("include_inactive") != "true":
            qs = qs.filter(is_active=True)
        return qs


class ExchangeRateViewSet(viewsets.ModelViewSet):
    serializer_class = ExchangeRateSerializer
    permission_classes = [IsAuthenticated, CurrenciesPermission]
    pagination_class = FoundationPagination
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["base_currency__code", "quote_currency__code"]
    ordering_fields = ["effective_date", "created_at"]
    ordering = ["-effective_date", "-created_at"]

    def get_queryset(self):
        tenant = self.request.user.tenant
        qs = ExchangeRate.objects.filter(tenant=tenant).select_related(
            "base_currency",
            "quote_currency",
        )
        df = self.request.query_params.get("effective_date_from")
        dt = self.request.query_params.get("effective_date_to")
        pair = self.request.query_params.get("currency_pair")
        if df:
            qs = qs.filter(effective_date__gte=df)
        if dt:
            qs = qs.filter(effective_date__lte=dt)
        if pair:
            # Format BASE_QUOTE e.g. USD_EUR
            parts = pair.upper().split("_")
            if len(parts) == 2:
                base_c, quote_c = parts
                qs = qs.filter(
                    base_currency__code=base_c,
                    quote_currency__code=quote_c,
                )
        return qs


class PartyViewSet(viewsets.ModelViewSet):
    serializer_class = PartySerializer
    permission_classes = [IsAuthenticated, PartiesPermission]
    pagination_class = FoundationPagination
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["code", "display_name", "legal_name", "email"]
    ordering_fields = ["code", "display_name", "created_at"]
    ordering = ["code"]

    def get_queryset(self):
        tenant = self.request.user.tenant
        qs = Party.objects.filter(tenant=tenant).select_related("currency", "branch")
        if self.request.query_params.get("include_inactive") != "true":
            qs = qs.filter(is_active=True)
        fc = self.request.query_params.get("financial_classification")
        if fc:
            qs = qs.filter(financial_classification=fc)
        return qs

    def perform_destroy(self, instance: Party) -> None:
        instance.is_active = False
        instance.save(update_fields=["is_active", "updated_at"])


class JobViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, JobsPermission]
    pagination_class = FoundationPagination
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["job_no", "origin", "destination"]
    ordering_fields = ["job_no", "status", "created_at", "opened_at"]
    ordering = ["-created_at"]

    def get_serializer_class(self):
        if self.action == "list":
            return JobListSerializer
        return JobSerializer

    def get_queryset(self):
        tenant = self.request.user.tenant
        qs = Job.objects.filter(tenant=tenant).select_related(
            "primary_customer",
            "shipper",
            "consignee",
            "branch",
            "salesperson",
        )
        st = self.request.query_params.get("status")
        if st:
            qs = qs.filter(status=st)
        mt = self.request.query_params.get("module_type")
        if mt:
            qs = qs.filter(module_type=mt)
        pc = self.request.query_params.get("primary_customer")
        if pc:
            qs = qs.filter(primary_customer_id=pc)
        return qs

    def destroy(self, request, *args, **kwargs):
        job = self.get_object()
        transition_job_status(
            job=job,
            to_status=JobStatus.CANCELLED,
            user=request.user,
            tenant_id=request.user.tenant_id,
            note="Deleted via API",
        )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=True,
        methods=["post"],
        url_path="transition",
    )
    def transition(self, request, pk=None):
        job = self.get_object()
        ser = JobStatusTransitionSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        transition_job_status(
            job=job,
            to_status=ser.validated_data["status"],
            user=request.user,
            tenant_id=request.user.tenant_id,
            note=ser.validated_data.get("note") or "",
        )
        job.refresh_from_db()
        return Response(JobSerializer(job, context={"request": request}).data)

    @action(
        detail=True,
        methods=["get"],
        permission_classes=[IsAuthenticated, JobsReadPermission],
    )
    def profitability(self, request, pk=None):
        job = self.get_object()
        data = calculate_job_profitability(job)
        data["currency"] = data.get("base_currency_code") or job.primary_customer.currency.code
        return Response(data)

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated, JobsReadPermission])
    def status_history(self, request, pk=None):
        job = self.get_object()
        qs = JobStatusHistory.objects.filter(job=job).select_related("changed_by")
        page = self.paginate_queryset(qs)
        ser = JobStatusHistorySerializer(page or qs, many=True)
        if page is not None:
            return self.get_paginated_response(ser.data)
        return Response(ser.data)
