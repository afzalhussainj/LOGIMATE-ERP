"""
Accounting foundation: chart of accounts, vouchers, ledger entries, cheques.
"""

from __future__ import annotations

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.common.models import TimestampedModel
from apps.foundation.models import Branch, Currency, Job, Party
from apps.tenants.models import Tenant


class AccountingConfig(TimestampedModel):
    """Per-tenant accounting controls (base currency, period lock)."""

    tenant = models.OneToOneField(
        Tenant,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name="accounting_config",
    )
    base_currency = models.ForeignKey(
        Currency,
        on_delete=models.PROTECT,
        related_name="accounting_base_for_tenants",
        help_text="Functional/base currency for reporting",
    )
    transaction_lock_date = models.DateField(
        null=True,
        blank=True,
        help_text="Dates on or before this cannot receive new postings",
    )

    class Meta:
        db_table = "accounting_config"

    def clean(self) -> None:
        if self.base_currency_id and self.base_currency.tenant_id != self.tenant_id:
            raise ValidationError({"base_currency": "Currency must belong to the tenant."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class AccountType(models.TextChoices):
    ASSET = "asset", "Asset"
    LIABILITY = "liability", "Liability"
    EQUITY = "equity", "Equity"
    REVENUE = "revenue", "Revenue"
    EXPENSE = "expense", "Expense"


class ReportCategory(models.TextChoices):
    BALANCE_SHEET_ASSET = "bs_asset", "Balance sheet — asset"
    BALANCE_SHEET_LIABILITY = "bs_liability", "Balance sheet — liability"
    BALANCE_SHEET_EQUITY = "bs_equity", "Balance sheet — equity"
    PNL_REVENUE = "pnl_revenue", "P&L — revenue"
    PNL_EXPENSE = "pnl_expense", "P&L — expense"
    CASH_BANK = "cash_bank", "Cash / bank"
    OTHER = "other", "Other"


class Account(TimestampedModel):
    """Chart of accounts with optional hierarchy."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="gl_accounts")
    branch = models.ForeignKey(
        Branch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="gl_accounts",
    )
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="children",
    )
    account_type = models.CharField(max_length=16, choices=AccountType.choices, db_index=True)
    code = models.CharField(max_length=64, db_index=True)
    name = models.CharField(max_length=255)
    currency = models.ForeignKey(
        Currency,
        on_delete=models.PROTECT,
        related_name="gl_accounts",
    )
    report_category = models.CharField(
        max_length=32,
        choices=ReportCategory.choices,
        default=ReportCategory.OTHER,
        db_index=True,
    )
    linked_party = models.ForeignKey(
        Party,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="linked_gl_accounts",
    )
    is_active = models.BooleanField(default=True, db_index=True)
    is_locked = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Locked accounts cannot receive manual postings",
    )

    class Meta:
        db_table = "accounting_accounts"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "code"], name="uniq_gl_account_code_per_tenant"),
        ]
        indexes = [
            models.Index(fields=["tenant", "account_type"]),
            models.Index(fields=["tenant", "is_active"]),
        ]

    def clean(self) -> None:
        if self.currency_id and self.currency.tenant_id != self.tenant_id:
            raise ValidationError({"currency": "Currency must belong to tenant."})
        if self.branch_id and self.branch.tenant_id != self.tenant_id:
            raise ValidationError({"branch": "Branch must belong to tenant."})
        if self.linked_party_id and self.linked_party.tenant_id != self.tenant_id:
            raise ValidationError({"linked_party": "Party must belong to tenant."})
        if self.parent_id:
            if self.parent.tenant_id != self.tenant_id:
                raise ValidationError({"parent": "Parent account must belong to same tenant."})
            if self.parent_id == self.pk:
                raise ValidationError({"parent": "Cannot be own parent."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.code} {self.name}"


class VoucherType(models.TextChoices):
    JV = "jv", "Journal voucher"
    BPV = "bpv", "Bank payment voucher"
    BRV = "brv", "Bank receipt voucher"
    CPV = "cpv", "Cash payment voucher"
    CRV = "crv", "Cash receipt voucher"
    BANK_BOOK = "bank_book", "Bank book"
    CASH_BOOK = "cash_book", "Cash book"


class VoucherStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    POSTED = "posted", "Posted"
    REVERSED = "reversed", "Reversed"


class Voucher(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="vouchers")
    branch = models.ForeignKey(
        Branch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="vouchers",
    )
    voucher_type = models.CharField(max_length=32, choices=VoucherType.choices, db_index=True)
    voucher_no = models.CharField(max_length=64, db_index=True)
    voucher_date = models.DateField(db_index=True)
    reference_no = models.CharField(max_length=128, blank=True)
    narration = models.TextField(blank=True)
    status = models.CharField(
        max_length=16,
        choices=VoucherStatus.choices,
        default=VoucherStatus.DRAFT,
        db_index=True,
    )
    reversed_from = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reversal_vouchers",
    )
    posted_at = models.DateTimeField(null=True, blank=True)
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="posted_vouchers",
    )

    class Meta:
        db_table = "accounting_vouchers"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "voucher_type", "voucher_no"],
                name="uniq_voucher_no_per_tenant_type",
            ),
        ]
        indexes = [
            models.Index(fields=["tenant", "voucher_date"]),
            models.Index(fields=["tenant", "status"]),
        ]

    def clean(self) -> None:
        if self.branch_id and self.branch.tenant_id != self.tenant_id:
            raise ValidationError({"branch": "Branch must belong to tenant."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class VoucherLine(TimestampedModel):
    voucher = models.ForeignKey(Voucher, on_delete=models.CASCADE, related_name="lines")
    line_no = models.PositiveIntegerField()
    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="voucher_lines")
    party = models.ForeignKey(
        Party,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="voucher_lines",
    )
    job = models.ForeignKey(
        Job,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="voucher_lines",
    )
    currency = models.ForeignKey(Currency, on_delete=models.PROTECT, related_name="voucher_lines")
    exchange_rate = models.DecimalField(
        max_digits=24,
        decimal_places=12,
        help_text="Multiplier: 1 unit of line currency = exchange_rate units of base currency",
    )
    debit = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    credit = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    amount_base_debit = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    amount_base_credit = models.DecimalField(max_digits=18, decimal_places=2, default=0)

    class Meta:
        db_table = "accounting_voucher_lines"
        constraints = [
            models.UniqueConstraint(fields=["voucher", "line_no"], name="uniq_voucher_line_no"),
        ]
        ordering = ["line_no"]

    def clean(self) -> None:
        if self.debit > 0 and self.credit > 0:
            raise ValidationError("Line cannot have both debit and credit.")
        if self.debit < 0 or self.credit < 0:
            raise ValidationError("Amounts cannot be negative.")
        if self.account.tenant_id != self.voucher.tenant_id:
            raise ValidationError({"account": "Account belongs to another tenant."})
        if self.currency.tenant_id != self.voucher.tenant_id:
            raise ValidationError({"currency": "Currency must belong to tenant."})
        if self.party_id and self.party.tenant_id != self.voucher.tenant_id:
            raise ValidationError({"party": "Party must belong to tenant."})
        if self.job_id and self.job.tenant_id != self.voucher.tenant_id:
            raise ValidationError({"job": "Job must belong to tenant."})


class LedgerEntry(TimestampedModel):
    """Immutable posting row derived from posted voucher lines."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="ledger_entries")
    voucher = models.ForeignKey(Voucher, on_delete=models.PROTECT, related_name="ledger_entries")
    voucher_line = models.ForeignKey(
        VoucherLine,
        on_delete=models.PROTECT,
        related_name="ledger_entries",
    )
    entry_date = models.DateField(db_index=True)
    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="ledger_entries")
    party = models.ForeignKey(
        Party,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ledger_entries",
    )
    job = models.ForeignKey(
        Job,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ledger_entries",
    )
    currency = models.ForeignKey(Currency, on_delete=models.PROTECT, related_name="ledger_entries")
    exchange_rate = models.DecimalField(max_digits=24, decimal_places=12)
    debit = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    credit = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    amount_base_debit = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    amount_base_credit = models.DecimalField(max_digits=18, decimal_places=2, default=0)

    class Meta:
        db_table = "accounting_ledger_entries"
        indexes = [
            models.Index(fields=["tenant", "entry_date", "account"]),
            models.Index(fields=["tenant", "account"]),
            models.Index(fields=["tenant", "party"]),
            models.Index(fields=["tenant", "job"]),
        ]


class ChequeStatus(models.TextChoices):
    ISSUED = "issued", "Issued"
    PENDING = "pending", "Pending clearance"
    CLEARED = "cleared", "Cleared"
    CANCELLED = "cancelled", "Cancelled"


class Cheque(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="cheques")
    cheque_no = models.CharField(max_length=64, db_index=True)
    bank_account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name="cheques",
        help_text="Typically a bank/cash GL account",
    )
    issue_date = models.DateField(db_index=True)
    status = models.CharField(
        max_length=16,
        choices=ChequeStatus.choices,
        default=ChequeStatus.ISSUED,
        db_index=True,
    )
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    voucher = models.ForeignKey(
        Voucher,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cheques",
    )

    class Meta:
        db_table = "accounting_cheques"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "cheque_no"], name="uniq_cheque_no_per_tenant"),
        ]
        indexes = [
            models.Index(fields=["tenant", "status"]),
        ]

    def clean(self) -> None:
        if self.bank_account.tenant_id != self.tenant_id:
            raise ValidationError({"bank_account": "Bank account must belong to tenant."})
        if self.bank_account.account_type != AccountType.ASSET:
            raise ValidationError({"bank_account": "Bank account should be an asset account."})
        if self.voucher_id and self.voucher.tenant_id != self.tenant_id:
            raise ValidationError({"voucher": "Voucher must belong to tenant."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class AccountingAuditAction(models.TextChoices):
    VOUCHER_CREATED = "voucher_created", "Voucher created"
    VOUCHER_UPDATED = "voucher_updated", "Voucher updated"
    VOUCHER_POSTED = "voucher_posted", "Voucher posted"
    VOUCHER_REVERSED = "voucher_reversed", "Voucher reversed"
    CHEQUE_CREATED = "cheque_created", "Cheque created"
    CHEQUE_UPDATED = "cheque_updated", "Cheque updated"
    CONFIG_UPDATED = "config_updated", "Accounting config updated"
    EXPENSE_POSTED = "expense_posted", "Operational expense posted"
    EXPENSE_CANCELLED = "expense_cancelled", "Operational expense cancelled"
    INVOICE_POSTED = "invoice_posted", "Operational invoice posted"
    INVOICE_CANCELLED = "invoice_cancelled", "Operational invoice cancelled"
    DEBIT_NOTE_POSTED = "debit_note_posted", "Debit note posted"
    DEBIT_NOTE_CANCELLED = "debit_note_cancelled", "Debit note cancelled"
    CREDIT_NOTE_POSTED = "credit_note_posted", "Credit note posted"
    CREDIT_NOTE_CANCELLED = "credit_note_cancelled", "Credit note cancelled"


class AccountingAuditLog(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="accounting_audit_logs")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="accounting_audit_logs",
    )
    action = models.CharField(max_length=64, choices=AccountingAuditAction.choices, db_index=True)
    object_type = models.CharField(max_length=64, db_index=True)
    object_id = models.BigIntegerField(db_index=True)
    payload = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "accounting_audit_logs"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant", "object_type", "object_id"]),
            models.Index(fields=["tenant", "created_at"]),
        ]


class VoucherNumberSequence(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="voucher_sequences")
    voucher_type = models.CharField(max_length=32, choices=VoucherType.choices)
    year = models.PositiveIntegerField()
    last_sequence = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "accounting_voucher_sequences"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "voucher_type", "year"],
                name="uniq_voucher_seq_per_tenant_type_year",
            ),
        ]
