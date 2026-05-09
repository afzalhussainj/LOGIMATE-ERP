"""ViewSets for accounting APIs."""

from __future__ import annotations

from datetime import date

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Account, AccountingAuditLog, Cheque, Voucher, VoucherStatus
from apps.accounts.permissions import (
    ChartAccountsPermission,
    ChequePermission,
    ReportsPermission,
    VoucherPermission,
    VoucherPostPermission,
)
from apps.accounts.serializers import (
    AccountingAuditLogSerializer,
    AccountMappingSerializer,
    AccountSerializer,
    ChequeSerializer,
    ReverseVoucherSerializer,
    VoucherSerializer,
)
from apps.accounts.services.posting import post_voucher, reverse_voucher
from apps.accounts.services.selectors import ledger_report, trial_balance
from apps.foundation.views import FoundationPagination


class AccountViewSet(viewsets.ModelViewSet):
    serializer_class = AccountSerializer
    permission_classes = [IsAuthenticated, ChartAccountsPermission]
    pagination_class = FoundationPagination
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["code", "name"]
    ordering_fields = ["code", "name", "created_at"]
    ordering = ["code"]

    def get_queryset(self):
        qs = Account.objects.filter(tenant=self.request.user.tenant).select_related(
            "currency",
            "branch",
            "parent",
            "linked_party",
        )
        parent = self.request.query_params.get("parent")
        if parent == "null":
            qs = qs.filter(parent__isnull=True)
        elif parent:
            qs = qs.filter(parent_id=parent)
        acct_type = self.request.query_params.get("account_type")
        if acct_type:
            qs = qs.filter(account_type=acct_type)
        branch = self.request.query_params.get("branch")
        if branch:
            qs = qs.filter(branch_id=branch)
        return qs

    @action(detail=True, methods=["patch"], url_path="mapping")
    def mapping(self, request, pk=None):
        account = self.get_object()
        ser = AccountMappingSerializer(account, data=request.data, partial=True, context={"request": request})
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(AccountSerializer(account, context={"request": request}).data)


class VoucherViewSet(viewsets.ModelViewSet):
    serializer_class = VoucherSerializer
    permission_classes = [IsAuthenticated, VoucherPermission]
    pagination_class = FoundationPagination
    filter_backends = [OrderingFilter, SearchFilter]
    search_fields = ["voucher_no", "reference_no", "narration"]
    ordering_fields = ["voucher_date", "created_at", "voucher_no"]
    ordering = ["-voucher_date", "-id"]

    def get_queryset(self):
        qs = Voucher.objects.filter(tenant=self.request.user.tenant).prefetch_related(
            "lines__account",
            "lines__currency",
        )
        st = self.request.query_params.get("status")
        if st:
            qs = qs.filter(status=st)
        vt = self.request.query_params.get("voucher_type")
        if vt:
            qs = qs.filter(voucher_type=vt)
        df = self.request.query_params.get("date_from")
        dt = self.request.query_params.get("date_to")
        if df:
            qs = qs.filter(voucher_date__gte=df)
        if dt:
            qs = qs.filter(voucher_date__lte=dt)
        branch = self.request.query_params.get("branch")
        if branch:
            qs = qs.filter(branch_id=branch)
        return qs

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        return ctx

    def perform_destroy(self, instance):
        from rest_framework.exceptions import ValidationError

        if instance.status != VoucherStatus.DRAFT:
            raise ValidationError({"detail": "Only draft vouchers can be deleted."})
        instance.delete()

    @action(
        detail=True,
        methods=["post"],
        url_path="post",
        permission_classes=[IsAuthenticated, VoucherPostPermission],
    )
    def submit(self, request, pk=None):
        voucher = self.get_object()
        voucher = post_voucher(voucher=voucher, user=request.user)
        return Response(VoucherSerializer(voucher, context={"request": request}).data)

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated, VoucherPostPermission])
    def reverse(self, request, pk=None):
        voucher = self.get_object()
        ser = ReverseVoucherSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        rev = reverse_voucher(
            voucher=voucher,
            user=request.user,
            narration=ser.validated_data.get("narration") or "",
        )
        return Response(VoucherSerializer(rev, context={"request": request}).data, status=status.HTTP_201_CREATED)


class LedgerReportView(APIView):
    permission_classes = [IsAuthenticated, ReportsPermission]

    def get(self, request):
        tenant_id = request.user.tenant_id
        date_from = request.query_params.get("date_from")
        date_to = request.query_params.get("date_to")
        if not date_from or not date_to:
            return Response(
                {"detail": "date_from and date_to are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        data = ledger_report(
            tenant_id=tenant_id,
            date_from=date.fromisoformat(date_from),
            date_to=date.fromisoformat(date_to),
            account_id=int(request.query_params["account"]) if request.query_params.get("account") else None,
            party_id=int(request.query_params["party"]) if request.query_params.get("party") else None,
            job_id=int(request.query_params["job"]) if request.query_params.get("job") else None,
            branch_id=int(request.query_params["branch"]) if request.query_params.get("branch") else None,
            currency_id=int(request.query_params["currency"]) if request.query_params.get("currency") else None,
        )
        return Response({"results": data, "count": len(data)})


class TrialBalanceView(APIView):
    permission_classes = [IsAuthenticated, ReportsPermission]

    def get(self, request):
        tenant_id = request.user.tenant_id
        date_from = request.query_params.get("date_from")
        date_to = request.query_params.get("date_to")
        if not date_from or not date_to:
            return Response(
                {"detail": "date_from and date_to are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        branch_id = int(request.query_params["branch"]) if request.query_params.get("branch") else None
        data = trial_balance(
            tenant_id=tenant_id,
            date_from=date.fromisoformat(date_from),
            date_to=date.fromisoformat(date_to),
            branch_id=branch_id,
        )
        return Response({"results": data, "count": len(data)})


class ChequeViewSet(viewsets.ModelViewSet):
    serializer_class = ChequeSerializer
    permission_classes = [IsAuthenticated, ChequePermission]
    pagination_class = FoundationPagination
    filter_backends = [OrderingFilter, SearchFilter]
    search_fields = ["cheque_no"]
    ordering_fields = ["issue_date", "created_at"]
    ordering = ["-issue_date"]

    def get_queryset(self):
        qs = Cheque.objects.filter(tenant=self.request.user.tenant).select_related(
            "bank_account",
            "voucher",
        )
        st = self.request.query_params.get("status")
        if st:
            qs = qs.filter(status=st)
        df = self.request.query_params.get("date_from")
        dt = self.request.query_params.get("date_to")
        if df:
            qs = qs.filter(issue_date__gte=df)
        if dt:
            qs = qs.filter(issue_date__lte=dt)
        return qs


class AccountingAuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """Basic audit trail listing for accounting actions."""

    serializer_class = AccountingAuditLogSerializer
    permission_classes = [IsAuthenticated, ReportsPermission]
    pagination_class = FoundationPagination

    def get_queryset(self):
        qs = AccountingAuditLog.objects.filter(tenant=self.request.user.tenant).order_by("-created_at")
        action_filter = self.request.query_params.get("action")
        if action_filter:
            qs = qs.filter(action=action_filter)
        return qs
