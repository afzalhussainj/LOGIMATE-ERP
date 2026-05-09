"""REST APIs for operational finance."""

from __future__ import annotations

from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.foundation.views import FoundationPagination
from apps.opfinance.models import CreditNote, DebitNote, Expense, Invoice, OperationalDocStatus
from apps.opfinance.permissions import (
    CreditNotePermission,
    CreditNotePostPermission,
    DebitNotePermission,
    DebitNotePostPermission,
    ExpensePermission,
    ExpensePostPermission,
    InvoicePermission,
    InvoicePostPermission,
    ProfitabilityPermission,
)
from apps.opfinance.serializers import (
    CancelConfirmSerializer,
    CreditNoteSerializer,
    DebitNoteSerializer,
    ExpenseSerializer,
    InvoiceSerializer,
)
from apps.opfinance.services.posting import (
    cancel_credit_note,
    cancel_debit_note,
    cancel_expense,
    cancel_invoice,
    post_credit_note,
    post_debit_note,
    post_expense,
    post_invoice,
)
from apps.opfinance.services.reporting import profitability_aggregate


class ExpenseViewSet(viewsets.ModelViewSet):
    serializer_class = ExpenseSerializer
    permission_classes = [IsAuthenticated, ExpensePermission]
    pagination_class = FoundationPagination
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["expense_no", "vendor_invoice_ref", "narration"]
    ordering_fields = ["document_date", "created_at", "expense_no"]
    ordering = ["-document_date", "-id"]

    def get_queryset(self):
        qs = Expense.objects.filter(tenant=self.request.user.tenant).prefetch_related(
            "lines__expense_account",
            "lines",
        )
        st = self.request.query_params.get("status")
        if st:
            qs = qs.filter(status=st)
        job = self.request.query_params.get("job")
        if job:
            qs = qs.filter(job_id=job)
        mt = self.request.query_params.get("module_type")
        if mt:
            qs = qs.filter(module_type=mt)
        tt = self.request.query_params.get("trucking_trip")
        if tt:
            qs = qs.filter(trucking_trip_id=tt)
        return qs

    def perform_destroy(self, instance):
        if instance.status != OperationalDocStatus.DRAFT:
            raise ValidationError({"detail": "Only draft expenses can be deleted."})
        instance.delete()

    @action(
        detail=True,
        methods=["post"],
        url_path="post",
        permission_classes=[IsAuthenticated, ExpensePostPermission],
    )
    def submit(self, request, pk=None):
        expense = self.get_object()
        expense = post_expense(expense=expense, user=request.user)
        return Response(ExpenseSerializer(expense, context={"request": request}).data)

    @action(
        detail=True,
        methods=["post"],
        url_path="cancel",
        permission_classes=[IsAuthenticated, ExpensePostPermission],
    )
    def cancel(self, request, pk=None):
        ser = CancelConfirmSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        expense = self.get_object()
        expense = cancel_expense(expense=expense, user=request.user)
        return Response(ExpenseSerializer(expense, context={"request": request}).data)


class InvoiceViewSet(viewsets.ModelViewSet):
    serializer_class = InvoiceSerializer
    permission_classes = [IsAuthenticated, InvoicePermission]
    pagination_class = FoundationPagination
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["invoice_no", "narration"]
    ordering_fields = ["document_date", "created_at", "invoice_no"]
    ordering = ["-document_date", "-id"]

    def get_queryset(self):
        qs = Invoice.objects.filter(tenant=self.request.user.tenant).prefetch_related(
            "lines__revenue_account",
            "lines",
        )
        st = self.request.query_params.get("status")
        if st:
            qs = qs.filter(status=st)
        job = self.request.query_params.get("job")
        if job:
            qs = qs.filter(job_id=job)
        mt = self.request.query_params.get("module_type")
        if mt:
            qs = qs.filter(module_type=mt)
        tt = self.request.query_params.get("trucking_trip")
        if tt:
            qs = qs.filter(trucking_trip_id=tt)
        return qs

    def perform_destroy(self, instance):
        if instance.status != OperationalDocStatus.DRAFT:
            raise ValidationError({"detail": "Only draft invoices can be deleted."})
        instance.delete()

    @action(
        detail=True,
        methods=["post"],
        url_path="post",
        permission_classes=[IsAuthenticated, InvoicePostPermission],
    )
    def submit(self, request, pk=None):
        invoice = self.get_object()
        invoice = post_invoice(invoice=invoice, user=request.user)
        return Response(InvoiceSerializer(invoice, context={"request": request}).data)

    @action(
        detail=True,
        methods=["post"],
        url_path="cancel",
        permission_classes=[IsAuthenticated, InvoicePostPermission],
    )
    def cancel(self, request, pk=None):
        ser = CancelConfirmSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        invoice = self.get_object()
        invoice = cancel_invoice(invoice=invoice, user=request.user)
        return Response(InvoiceSerializer(invoice, context={"request": request}).data)


class DebitNoteViewSet(viewsets.ModelViewSet):
    serializer_class = DebitNoteSerializer
    permission_classes = [IsAuthenticated, DebitNotePermission]
    pagination_class = FoundationPagination
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["note_no", "narration"]
    ordering_fields = ["document_date", "created_at", "note_no"]
    ordering = ["-document_date", "-id"]

    def get_queryset(self):
        qs = DebitNote.objects.filter(tenant=self.request.user.tenant).prefetch_related(
            "lines__revenue_account",
            "lines",
        )
        st = self.request.query_params.get("status")
        if st:
            qs = qs.filter(status=st)
        job = self.request.query_params.get("job")
        if job:
            qs = qs.filter(job_id=job)
        return qs

    def perform_destroy(self, instance):
        if instance.status != OperationalDocStatus.DRAFT:
            raise ValidationError({"detail": "Only draft debit notes can be deleted."})
        instance.delete()

    @action(
        detail=True,
        methods=["post"],
        url_path="post",
        permission_classes=[IsAuthenticated, DebitNotePostPermission],
    )
    def submit(self, request, pk=None):
        dn = self.get_object()
        dn = post_debit_note(debit_note=dn, user=request.user)
        return Response(DebitNoteSerializer(dn, context={"request": request}).data)

    @action(
        detail=True,
        methods=["post"],
        url_path="cancel",
        permission_classes=[IsAuthenticated, DebitNotePostPermission],
    )
    def cancel(self, request, pk=None):
        ser = CancelConfirmSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        dn = self.get_object()
        dn = cancel_debit_note(debit_note=dn, user=request.user)
        return Response(DebitNoteSerializer(dn, context={"request": request}).data)


class CreditNoteViewSet(viewsets.ModelViewSet):
    serializer_class = CreditNoteSerializer
    permission_classes = [IsAuthenticated, CreditNotePermission]
    pagination_class = FoundationPagination
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["note_no", "narration"]
    ordering_fields = ["document_date", "created_at", "note_no"]
    ordering = ["-document_date", "-id"]

    def get_queryset(self):
        qs = CreditNote.objects.filter(tenant=self.request.user.tenant).prefetch_related(
            "lines__revenue_account",
            "lines",
        )
        st = self.request.query_params.get("status")
        if st:
            qs = qs.filter(status=st)
        job = self.request.query_params.get("job")
        if job:
            qs = qs.filter(job_id=job)
        return qs

    def perform_destroy(self, instance):
        if instance.status != OperationalDocStatus.DRAFT:
            raise ValidationError({"detail": "Only draft credit notes can be deleted."})
        instance.delete()

    @action(
        detail=True,
        methods=["post"],
        url_path="post",
        permission_classes=[IsAuthenticated, CreditNotePostPermission],
    )
    def submit(self, request, pk=None):
        cn = self.get_object()
        cn = post_credit_note(credit_note=cn, user=request.user)
        return Response(CreditNoteSerializer(cn, context={"request": request}).data)

    @action(
        detail=True,
        methods=["post"],
        url_path="cancel",
        permission_classes=[IsAuthenticated, CreditNotePostPermission],
    )
    def cancel(self, request, pk=None):
        ser = CancelConfirmSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        cn = self.get_object()
        cn = cancel_credit_note(credit_note=cn, user=request.user)
        return Response(CreditNoteSerializer(cn, context={"request": request}).data)


class ProfitabilityReportView(APIView):
    permission_classes = [IsAuthenticated, ProfitabilityPermission]

    def get(self, request):
        tenant_id = request.user.tenant_id
        job_id = request.query_params.get("job")
        pc = request.query_params.get("primary_customer")
        hawb = request.query_params.get("hawb")
        hbl = request.query_params.get("hbl")
        mawb = request.query_params.get("mawb")
        mbl = request.query_params.get("mbl")
        ae_hawb = request.query_params.get("air_export_hawb")
        si_hbl = request.query_params.get("sea_import_hbl")
        sx_hbl = request.query_params.get("sea_export_hbl")
        cc_sheet = request.query_params.get("clearance_job_sheet")
        module_type = request.query_params.get("module_type") or request.query_params.get("module")

        shipment_refs = {}
        for key, val in (
            ("hawb", hawb),
            ("hbl", hbl),
            ("mawb", mawb),
            ("mbl", mbl),
        ):
            if val:
                shipment_refs[key] = val

        data = profitability_aggregate(
            tenant_id=tenant_id,
            job_id=int(job_id) if job_id else None,
            module_type=module_type if module_type else None,
            primary_customer_id=int(pc) if pc else None,
            shipment_refs=shipment_refs or None,
            air_export_hawb_id=int(ae_hawb) if ae_hawb else None,
            sea_import_hbl_id=int(si_hbl) if si_hbl else None,
            sea_export_hbl_id=int(sx_hbl) if sx_hbl else None,
            clearance_job_sheet_id=int(cc_sheet) if cc_sheet else None,
        )
        return Response(data)

