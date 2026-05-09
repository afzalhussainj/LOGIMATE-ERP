"""
Operational finance: shared expenses, invoices, and customer debit/credit notes.
Posted documents generate balanced journal vouchers and ledger entries.
"""

from __future__ import annotations

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.accounts.models import Account, Voucher
from apps.common.models import TimestampedModel
from apps.foundation.models import Branch, Currency, Job, JobModuleType, Party
from apps.tenants.models import Tenant


class OperationalDocStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    POSTED = "posted", "Posted"
    CANCELLED = "cancelled", "Cancelled"


class InvoiceKind(models.TextChoices):
    LOCAL = "local", "Local"
    FOREIGN = "foreign", "Foreign / other"


class InvoiceConsolidationRole(models.TextChoices):
    STANDALONE = "standalone", "Standalone"
    MASTER = "master", "Master / consolidated header"
    CONSOLIDATED_CHILD = "consolidated_child", "Line detail under master"


class OperationalSequenceKind(models.TextChoices):
    EXPENSE = "expense", "Expense"
    INVOICE = "invoice", "Invoice"
    DEBIT_NOTE = "debit_note", "Debit note"
    CREDIT_NOTE = "credit_note", "Credit note"


class OperationalSequence(TimestampedModel):
    """Atomic document numbering per tenant, kind, and calendar year."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="operational_sequences")
    kind = models.CharField(max_length=32, choices=OperationalSequenceKind.choices)
    year = models.PositiveIntegerField()
    last_sequence = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "opfinance_sequences"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "kind", "year"],
                name="uniq_opfinance_seq_tenant_kind_year",
            ),
        ]


class Expense(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="expenses")
    job = models.ForeignKey(Job, on_delete=models.PROTECT, related_name="expenses")
    module_type = models.CharField(max_length=32, choices=JobModuleType.choices, db_index=True)
    branch = models.ForeignKey(
        Branch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="expenses",
    )
    vendor_party = models.ForeignKey(
        Party,
        on_delete=models.PROTECT,
        related_name="expenses_as_vendor",
    )
    expense_no = models.CharField(max_length=64, db_index=True)
    document_date = models.DateField(db_index=True)
    vendor_invoice_ref = models.CharField(max_length=128, blank=True)
    currency = models.ForeignKey(Currency, on_delete=models.PROTECT, related_name="expenses")
    exchange_rate = models.DecimalField(
        max_digits=24,
        decimal_places=12,
        help_text="1 unit of document currency to base currency",
    )
    payable_account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name="expenses_payable_side",
        help_text="Credit side (e.g. accounts payable control)",
    )
    shipment_refs = models.JSONField(default=dict, blank=True)
    air_import_hawb = models.ForeignKey(
        "air_import.AirImportHAWB",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="expenses",
    )
    air_export_hawb = models.ForeignKey(
        "air_export.AirExportHAWB",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="expenses",
    )
    sea_import_hbl = models.ForeignKey(
        "sea_import.SeaImportHBL",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="expenses",
    )
    sea_export_hbl = models.ForeignKey(
        "sea_export.SeaExportHBL",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="expenses",
    )
    clearance_job_sheet = models.ForeignKey(
        "custom_clearance.ClearanceJobSheet",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="expenses",
    )
    trucking_trip = models.ForeignKey(
        "trucking.TruckingTrip",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="expenses",
    )
    narration = models.TextField(blank=True)
    status = models.CharField(
        max_length=16,
        choices=OperationalDocStatus.choices,
        default=OperationalDocStatus.DRAFT,
        db_index=True,
    )
    posted_voucher = models.ForeignKey(
        Voucher,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="source_expenses",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="expenses_created",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="expenses_updated",
    )

    class Meta:
        db_table = "opfinance_expenses"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "expense_no"], name="uniq_expense_no_per_tenant"),
            models.UniqueConstraint(
                fields=["tenant", "vendor_party", "vendor_invoice_ref"],
                name="uniq_expense_vendor_invoice_ref_per_vendor",
                condition=models.Q(vendor_invoice_ref__gt=""),
            ),
        ]
        indexes = [
            models.Index(fields=["tenant", "job", "status"]),
            models.Index(fields=["tenant", "document_date"]),
        ]

    def clean(self) -> None:
        if self.job.tenant_id != self.tenant_id:
            raise ValidationError({"job": "Job belongs to another tenant."})
        if self.module_type != self.job.module_type:
            raise ValidationError({"module_type": "Must match the job module type."})
        if self.vendor_party.tenant_id != self.tenant_id:
            raise ValidationError({"vendor_party": "Party must belong to tenant."})
        if self.currency.tenant_id != self.tenant_id:
            raise ValidationError({"currency": "Currency must belong to tenant."})
        if self.payable_account.tenant_id != self.tenant_id:
            raise ValidationError({"payable_account": "Account must belong to tenant."})
        if self.branch_id and self.branch.tenant_id != self.tenant_id:
            raise ValidationError({"branch": "Branch must belong to tenant."})
        if self.air_import_hawb_id:
            if self.air_import_hawb.tenant_id != self.tenant_id:
                raise ValidationError({"air_import_hawb": "HAWB must belong to tenant."})
            if self.air_import_hawb.job_id != self.job_id:
                raise ValidationError({"job": "Must match the Air Import HAWB job."})
        if self.air_export_hawb_id:
            if self.air_export_hawb.tenant_id != self.tenant_id:
                raise ValidationError({"air_export_hawb": "HAWB must belong to tenant."})
            if self.air_export_hawb.job_id != self.job_id:
                raise ValidationError({"job": "Must match the Air Export HAWB job."})
        if self.sea_import_hbl_id:
            if self.sea_import_hbl.tenant_id != self.tenant_id:
                raise ValidationError({"sea_import_hbl": "HBL must belong to tenant."})
            if self.sea_import_hbl.job_id != self.job_id:
                raise ValidationError({"job": "Must match the Sea Import HBL job."})
        if self.sea_export_hbl_id:
            if self.sea_export_hbl.tenant_id != self.tenant_id:
                raise ValidationError({"sea_export_hbl": "HBL must belong to tenant."})
            if self.sea_export_hbl.job_id != self.job_id:
                raise ValidationError({"job": "Must match the Sea Export HBL job."})
        if self.clearance_job_sheet_id:
            if self.clearance_job_sheet.tenant_id != self.tenant_id:
                raise ValidationError({"clearance_job_sheet": "Clearance job sheet must belong to tenant."})
            if self.clearance_job_sheet.job_id != self.job_id:
                raise ValidationError({"job": "Must match the clearance job sheet job."})
        if self.trucking_trip_id:
            if self.trucking_trip.tenant_id != self.tenant_id:
                raise ValidationError({"trucking_trip": "Trip must belong to tenant."})
            if self.trucking_trip.trucking_container.job_id != self.job_id:
                raise ValidationError({"job": "Must match the trucking trip job."})
        hawb_refs = (
            bool(self.air_import_hawb_id),
            bool(self.air_export_hawb_id),
            bool(self.sea_import_hbl_id),
            bool(self.sea_export_hbl_id),
            bool(self.clearance_job_sheet_id),
            bool(self.trucking_trip_id),
        )
        if sum(hawb_refs) > 1:
            raise ValidationError(
                "Link expense to only one shipment reference (air HAWB, sea HBL, clearance job sheet, or trucking trip)."
            )
        if self.module_type == JobModuleType.SEA_EXPORT and not (self.vendor_invoice_ref or "").strip():
            raise ValidationError({"vendor_invoice_ref": "Vendor invoice reference is required for Sea Export expenses."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class ExpenseLine(TimestampedModel):
    expense = models.ForeignKey(Expense, on_delete=models.CASCADE, related_name="lines")
    line_no = models.PositiveIntegerField()
    expense_account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name="expense_lines",
    )
    description = models.CharField(max_length=512, blank=True)
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    amount_base = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    trucking_expense_category = models.CharField(
        max_length=32,
        blank=True,
        db_index=True,
        help_text="When expense is trucking-linked: fuel, toll, driver_charges, maintenance, other.",
    )

    class Meta:
        db_table = "opfinance_expense_lines"
        ordering = ["line_no"]
        constraints = [
            models.UniqueConstraint(fields=["expense", "line_no"], name="uniq_expense_line_no"),
        ]

    def clean(self) -> None:
        if self.amount <= 0:
            raise ValidationError({"amount": "Amount must be positive."})
        if self.expense_account.tenant_id != self.expense.tenant_id:
            raise ValidationError({"expense_account": "Account must belong to same tenant as expense."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class Invoice(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="invoices")
    job = models.ForeignKey(Job, on_delete=models.PROTECT, related_name="invoices")
    module_type = models.CharField(max_length=32, choices=JobModuleType.choices, db_index=True)
    branch = models.ForeignKey(
        Branch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="invoices",
    )
    customer_party = models.ForeignKey(
        Party,
        on_delete=models.PROTECT,
        related_name="invoices_as_customer",
    )
    invoice_no = models.CharField(max_length=64, db_index=True)
    document_date = models.DateField(db_index=True)
    invoice_kind = models.CharField(max_length=16, choices=InvoiceKind.choices, default=InvoiceKind.LOCAL)
    consolidation_role = models.CharField(
        max_length=32,
        choices=InvoiceConsolidationRole.choices,
        default=InvoiceConsolidationRole.STANDALONE,
    )
    parent_invoice = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="child_invoices",
    )
    currency = models.ForeignKey(Currency, on_delete=models.PROTECT, related_name="invoices")
    exchange_rate = models.DecimalField(max_digits=24, decimal_places=12)
    receivable_account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name="invoices_receivable_side",
        help_text="Debit side (e.g. accounts receivable control)",
    )
    shipment_refs = models.JSONField(default=dict, blank=True)
    air_import_hawb = models.ForeignKey(
        "air_import.AirImportHAWB",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="invoices",
    )
    air_export_hawb = models.ForeignKey(
        "air_export.AirExportHAWB",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="invoices",
    )
    air_export_mawb = models.ForeignKey(
        "air_export.AirExportMAWB",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="invoices",
    )
    sea_import_hbl = models.ForeignKey(
        "sea_import.SeaImportHBL",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="invoices",
    )
    sea_export_mbl = models.ForeignKey(
        "sea_export.SeaExportMBL",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="invoices",
    )
    sea_export_hbl = models.ForeignKey(
        "sea_export.SeaExportHBL",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="invoices",
    )
    clearance_job_sheet = models.ForeignKey(
        "custom_clearance.ClearanceJobSheet",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="invoices",
    )
    trucking_trip = models.ForeignKey(
        "trucking.TruckingTrip",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="invoices",
    )
    narration = models.TextField(blank=True)
    status = models.CharField(
        max_length=16,
        choices=OperationalDocStatus.choices,
        default=OperationalDocStatus.DRAFT,
        db_index=True,
    )
    posted_voucher = models.ForeignKey(
        Voucher,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="source_invoices",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="invoices_created",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="invoices_updated",
    )

    class Meta:
        db_table = "opfinance_invoices"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "invoice_no"], name="uniq_invoice_no_per_tenant"),
        ]
        indexes = [
            models.Index(fields=["tenant", "job", "status"]),
            models.Index(fields=["tenant", "document_date"]),
            models.Index(fields=["tenant", "parent_invoice"]),
        ]

    def clean(self) -> None:
        if self.job.tenant_id != self.tenant_id:
            raise ValidationError({"job": "Job belongs to another tenant."})
        if self.module_type != self.job.module_type:
            raise ValidationError({"module_type": "Must match the job module type."})
        if self.customer_party.tenant_id != self.tenant_id:
            raise ValidationError({"customer_party": "Party must belong to tenant."})
        if self.currency.tenant_id != self.tenant_id:
            raise ValidationError({"currency": "Currency must belong to tenant."})
        if self.receivable_account.tenant_id != self.tenant_id:
            raise ValidationError({"receivable_account": "Account must belong to tenant."})
        if self.branch_id and self.branch.tenant_id != self.tenant_id:
            raise ValidationError({"branch": "Branch must belong to tenant."})
        if self.consolidation_role == InvoiceConsolidationRole.CONSOLIDATED_CHILD:
            if not self.parent_invoice_id:
                raise ValidationError({"parent_invoice": "Master invoice is required for consolidated lines."})
            if self.parent_invoice.consolidation_role != InvoiceConsolidationRole.MASTER:
                raise ValidationError({"parent_invoice": "Parent must be a master invoice."})
            if self.parent_invoice.tenant_id != self.tenant_id:
                raise ValidationError({"parent_invoice": "Parent invoice belongs to another tenant."})
            if self.parent_invoice.job_id != self.job_id:
                same_export_mawb = (
                    self.parent_invoice.air_export_mawb_id
                    and self.air_export_mawb_id
                    and self.parent_invoice.air_export_mawb_id == self.air_export_mawb_id
                )
                same_sea_export_mbl = (
                    self.parent_invoice.sea_export_mbl_id
                    and self.sea_export_mbl_id
                    and self.parent_invoice.sea_export_mbl_id == self.sea_export_mbl_id
                )
                if not (same_export_mawb or same_sea_export_mbl):
                    raise ValidationError(
                        {"parent_invoice": "Master invoice must be for the same job or same export MAWB/MBL."}
                    )
        if self.air_import_hawb_id:
            if self.air_import_hawb.tenant_id != self.tenant_id:
                raise ValidationError({"air_import_hawb": "HAWB must belong to tenant."})
            if self.air_import_hawb.job_id != self.job_id:
                raise ValidationError({"job": "Must match the Air Import HAWB job."})
        if self.air_export_hawb_id:
            if self.air_export_hawb.tenant_id != self.tenant_id:
                raise ValidationError({"air_export_hawb": "HAWB must belong to tenant."})
            if self.air_export_hawb.job_id != self.job_id:
                raise ValidationError({"job": "Must match the Air Export HAWB job."})
        if self.air_export_mawb_id and self.air_export_mawb.tenant_id != self.tenant_id:
            raise ValidationError({"air_export_mawb": "MAWB must belong to tenant."})
        if self.sea_import_hbl_id:
            if self.sea_import_hbl.tenant_id != self.tenant_id:
                raise ValidationError({"sea_import_hbl": "HBL must belong to tenant."})
            if self.sea_import_hbl.job_id != self.job_id:
                raise ValidationError({"job": "Must match the Sea Import HBL job."})
        if self.sea_export_hbl_id:
            if self.sea_export_hbl.tenant_id != self.tenant_id:
                raise ValidationError({"sea_export_hbl": "HBL must belong to tenant."})
            if self.sea_export_hbl.job_id != self.job_id:
                raise ValidationError({"job": "Must match the Sea Export HBL job."})
        if self.clearance_job_sheet_id:
            if self.clearance_job_sheet.tenant_id != self.tenant_id:
                raise ValidationError({"clearance_job_sheet": "Clearance job sheet must belong to tenant."})
            if self.clearance_job_sheet.job_id != self.job_id:
                raise ValidationError({"job": "Must match the clearance job sheet job."})
        if self.trucking_trip_id:
            if self.trucking_trip.tenant_id != self.tenant_id:
                raise ValidationError({"trucking_trip": "Trip must belong to tenant."})
            if self.trucking_trip.trucking_container.job_id != self.job_id:
                raise ValidationError({"job": "Must match the trucking trip job."})
        if self.sea_export_mbl_id:
            if self.sea_export_mbl.tenant_id != self.tenant_id:
                raise ValidationError({"sea_export_mbl": "MBL must belong to tenant."})
            if self.consolidation_role == InvoiceConsolidationRole.CONSOLIDATED_CHILD:
                if self.sea_export_hbl_id and self.sea_export_hbl.mbl_id != self.sea_export_mbl_id:
                    raise ValidationError({"sea_export_mbl": "Must match the HBL's master BL."})
            elif self.job_id != self.sea_export_mbl.job_id:
                raise ValidationError({"job": "Must match the Sea Export MBL job."})
        hawb_refs = (
            bool(self.air_import_hawb_id),
            bool(self.air_export_hawb_id),
            bool(self.sea_import_hbl_id),
            bool(self.sea_export_hbl_id),
            bool(self.clearance_job_sheet_id),
            bool(self.trucking_trip_id),
        )
        if sum(hawb_refs) > 1:
            raise ValidationError(
                "Link invoice to only one shipment reference (air HAWB, sea HBL, clearance job sheet, or trucking trip)."
            )

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class InvoiceLine(TimestampedModel):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="lines")
    line_no = models.PositiveIntegerField()
    revenue_account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="invoice_lines")
    description = models.CharField(max_length=512, blank=True)
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    amount_base = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)

    class Meta:
        db_table = "opfinance_invoice_lines"
        ordering = ["line_no"]
        constraints = [
            models.UniqueConstraint(fields=["invoice", "line_no"], name="uniq_invoice_line_no"),
        ]

    def clean(self) -> None:
        if self.amount <= 0:
            raise ValidationError({"amount": "Amount must be positive."})
        if self.revenue_account.tenant_id != self.invoice.tenant_id:
            raise ValidationError({"revenue_account": "Account must belong to same tenant as invoice."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class DebitNote(TimestampedModel):
    """Customer debit note: additional revenue / AR (same pattern as invoice)."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="debit_notes")
    job = models.ForeignKey(Job, on_delete=models.PROTECT, related_name="debit_notes")
    module_type = models.CharField(max_length=32, choices=JobModuleType.choices, db_index=True)
    branch = models.ForeignKey(
        Branch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="debit_notes",
    )
    customer_party = models.ForeignKey(
        Party,
        on_delete=models.PROTECT,
        related_name="debit_notes_as_customer",
    )
    note_no = models.CharField(max_length=64, db_index=True)
    document_date = models.DateField(db_index=True)
    currency = models.ForeignKey(Currency, on_delete=models.PROTECT, related_name="debit_notes")
    exchange_rate = models.DecimalField(max_digits=24, decimal_places=12)
    receivable_account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name="debit_notes_receivable_side",
    )
    shipment_refs = models.JSONField(default=dict, blank=True)
    narration = models.TextField(blank=True)
    status = models.CharField(
        max_length=16,
        choices=OperationalDocStatus.choices,
        default=OperationalDocStatus.DRAFT,
        db_index=True,
    )
    posted_voucher = models.ForeignKey(
        Voucher,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="source_debit_notes",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="debit_notes_created",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="debit_notes_updated",
    )

    class Meta:
        db_table = "opfinance_debit_notes"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "note_no"], name="uniq_debit_note_no_per_tenant"),
        ]
        indexes = [
            models.Index(fields=["tenant", "job", "status"]),
        ]

    def clean(self) -> None:
        if self.job.tenant_id != self.tenant_id:
            raise ValidationError({"job": "Job belongs to another tenant."})
        if self.module_type != self.job.module_type:
            raise ValidationError({"module_type": "Must match the job module type."})
        if self.customer_party.tenant_id != self.tenant_id:
            raise ValidationError({"customer_party": "Party must belong to tenant."})
        if self.currency.tenant_id != self.tenant_id:
            raise ValidationError({"currency": "Currency must belong to tenant."})
        if self.receivable_account.tenant_id != self.tenant_id:
            raise ValidationError({"receivable_account": "Account must belong to tenant."})
        if self.branch_id and self.branch.tenant_id != self.tenant_id:
            raise ValidationError({"branch": "Branch must belong to tenant."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class DebitNoteLine(TimestampedModel):
    debit_note = models.ForeignKey(DebitNote, on_delete=models.CASCADE, related_name="lines")
    line_no = models.PositiveIntegerField()
    revenue_account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="debit_note_lines")
    description = models.CharField(max_length=512, blank=True)
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    amount_base = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)

    class Meta:
        db_table = "opfinance_debit_note_lines"
        ordering = ["line_no"]
        constraints = [
            models.UniqueConstraint(fields=["debit_note", "line_no"], name="uniq_debit_note_line_no"),
        ]

    def clean(self) -> None:
        if self.amount <= 0:
            raise ValidationError({"amount": "Amount must be positive."})
        if self.revenue_account.tenant_id != self.debit_note.tenant_id:
            raise ValidationError({"revenue_account": "Account must belong to same tenant."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class CreditNote(TimestampedModel):
    """Customer credit note: contra revenue / reduce AR."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="credit_notes")
    job = models.ForeignKey(Job, on_delete=models.PROTECT, related_name="credit_notes")
    module_type = models.CharField(max_length=32, choices=JobModuleType.choices, db_index=True)
    branch = models.ForeignKey(
        Branch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="credit_notes",
    )
    customer_party = models.ForeignKey(
        Party,
        on_delete=models.PROTECT,
        related_name="credit_notes_as_customer",
    )
    note_no = models.CharField(max_length=64, db_index=True)
    document_date = models.DateField(db_index=True)
    currency = models.ForeignKey(Currency, on_delete=models.PROTECT, related_name="credit_notes")
    exchange_rate = models.DecimalField(max_digits=24, decimal_places=12)
    receivable_account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name="credit_notes_receivable_side",
    )
    shipment_refs = models.JSONField(default=dict, blank=True)
    narration = models.TextField(blank=True)
    status = models.CharField(
        max_length=16,
        choices=OperationalDocStatus.choices,
        default=OperationalDocStatus.DRAFT,
        db_index=True,
    )
    posted_voucher = models.ForeignKey(
        Voucher,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="source_credit_notes",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="credit_notes_created",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="credit_notes_updated",
    )

    class Meta:
        db_table = "opfinance_credit_notes"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "note_no"], name="uniq_credit_note_no_per_tenant"),
        ]
        indexes = [
            models.Index(fields=["tenant", "job", "status"]),
        ]

    def clean(self) -> None:
        if self.job.tenant_id != self.tenant_id:
            raise ValidationError({"job": "Job belongs to another tenant."})
        if self.module_type != self.job.module_type:
            raise ValidationError({"module_type": "Must match the job module type."})
        if self.customer_party.tenant_id != self.tenant_id:
            raise ValidationError({"customer_party": "Party must belong to tenant."})
        if self.currency.tenant_id != self.tenant_id:
            raise ValidationError({"currency": "Currency must belong to tenant."})
        if self.receivable_account.tenant_id != self.tenant_id:
            raise ValidationError({"receivable_account": "Account must belong to tenant."})
        if self.branch_id and self.branch.tenant_id != self.tenant_id:
            raise ValidationError({"branch": "Branch must belong to tenant."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class CreditNoteLine(TimestampedModel):
    credit_note = models.ForeignKey(CreditNote, on_delete=models.CASCADE, related_name="lines")
    line_no = models.PositiveIntegerField()
    revenue_account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="credit_note_lines")
    description = models.CharField(max_length=512, blank=True)
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    amount_base = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)

    class Meta:
        db_table = "opfinance_credit_note_lines"
        ordering = ["line_no"]
        constraints = [
            models.UniqueConstraint(fields=["credit_note", "line_no"], name="uniq_credit_note_line_no"),
        ]

    def clean(self) -> None:
        if self.amount <= 0:
            raise ValidationError({"amount": "Amount must be positive."})
        if self.revenue_account.tenant_id != self.credit_note.tenant_id:
            raise ValidationError({"revenue_account": "Account must belong to same tenant."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class PaymentAllocation(TimestampedModel):
    """
    Extension point for AR/AP payment matching (stub).
    Wire payments to invoices/expenses in a future phase.
    """

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="payment_allocations")
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="payment_allocations",
    )
    expense = models.ForeignKey(
        Expense,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="payment_allocations",
    )
    allocated_amount_base = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    notes = models.CharField(max_length=512, blank=True)

    class Meta:
        db_table = "opfinance_payment_allocations"

    def clean(self) -> None:
        if not self.invoice_id and not self.expense_id:
            raise ValidationError("Allocate to an invoice and/or expense.")
        if self.invoice_id and self.invoice.tenant_id != self.tenant_id:
            raise ValidationError({"invoice": "Invoice belongs to another tenant."})
        if self.expense_id and self.expense.tenant_id != self.tenant_id:
            raise ValidationError({"expense": "Expense belongs to another tenant."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)
