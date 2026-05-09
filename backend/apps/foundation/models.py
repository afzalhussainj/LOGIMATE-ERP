"""
Shared domain foundation for freight operations: branches, parties, currencies, jobs.
"""

from __future__ import annotations

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.common.models import TimestampedModel
from apps.tenants.models import Tenant, validate_currency_code


class Branch(TimestampedModel):
    """Operational branch / office under a tenant."""

    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name="branches",
    )
    code = models.CharField(max_length=32, db_index=True)
    name = models.CharField(max_length=255)
    address_line = models.CharField(max_length=512, blank=True)
    city = models.CharField(max_length=128, blank=True)
    country = models.CharField(max_length=2, blank=True, help_text="ISO 3166-1 alpha-2")
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        db_table = "foundation_branches"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "code"], name="uniq_branch_code_per_tenant"),
        ]
        indexes = [
            models.Index(fields=["tenant", "is_active"]),
        ]

    def __str__(self) -> str:
        return f"{self.tenant_id}:{self.code}"


class Currency(TimestampedModel):
    """Tenant-scoped currency definition (ISO 4217 code)."""

    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name="currencies",
    )
    code = models.CharField(
        max_length=3,
        db_index=True,
        validators=[validate_currency_code],
        help_text="ISO 4217 currency code",
    )
    name = models.CharField(max_length=128)
    decimal_places = models.PositiveSmallIntegerField(default=2)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        db_table = "foundation_currencies"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "code"], name="uniq_currency_code_per_tenant"
            ),
        ]
        indexes = [
            models.Index(fields=["tenant", "is_active"]),
        ]

    def __str__(self) -> str:
        return f"{self.code}"


class ExchangeRate(TimestampedModel):
    """FX rate: quote currency units per one unit of base currency on effective_date."""

    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name="exchange_rates",
    )
    base_currency = models.ForeignKey(
        Currency,
        on_delete=models.CASCADE,
        related_name="base_rates",
    )
    quote_currency = models.ForeignKey(
        Currency,
        on_delete=models.CASCADE,
        related_name="quote_rates",
    )
    effective_date = models.DateField(db_index=True)
    rate = models.DecimalField(max_digits=24, decimal_places=12)

    class Meta:
        db_table = "foundation_exchange_rates"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "base_currency", "quote_currency", "effective_date"],
                name="uniq_fx_per_tenant_pair_date",
            ),
            models.CheckConstraint(check=models.Q(rate__gt=0), name="fx_rate_positive"),
        ]
        indexes = [
            models.Index(fields=["tenant", "effective_date"]),
        ]

    def clean(self) -> None:
        if self.base_currency_id and self.quote_currency_id:
            if self.base_currency_id == self.quote_currency_id:
                raise ValidationError("Base and quote currency must differ.")
            if (
                self.base_currency.tenant_id != self.tenant_id
                or self.quote_currency.tenant_id != self.tenant_id
            ):
                raise ValidationError("Currencies must belong to the same tenant as the rate.")

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class PartyRoleKey(models.TextChoices):
    CUSTOMER = "customer", "Customer"
    SHIPPER = "shipper", "Shipper"
    CONSIGNEE = "consignee", "Consignee"
    FOREIGN_AGENT = "foreign_agent", "Foreign agent"
    AIRLINE = "airline", "Airline"
    SHIPPING_LINE = "shipping_line", "Shipping line"
    TRANSPORTER = "transporter", "Transporter"
    CLEARING_AGENT = "clearing_agent", "Clearing agent"
    VENDOR = "vendor", "Vendor"
    BANK = "bank", "Bank"
    EMPLOYEE = "employee", "Employee / salesperson"


class FinancialClassification(models.TextChoices):
    DEBTOR_LOCAL = "debtor_local", "Debtor (local)"
    DEBTOR_FOREIGN = "debtor_foreign", "Debtor (foreign)"
    CREDITOR_LOCAL = "creditor_local", "Creditor (local)"
    CREDITOR_FOREIGN = "creditor_foreign", "Creditor (foreign)"
    NVOCC_LIABILITY = "nvocc_liability", "NVOCC liability"
    CLEARING_AGENT_LIABILITY = "clearing_agent_liability", "Clearing agent liability"
    NONE = "none", "Not classified"


class Party(TimestampedModel):
    """Master party record (customers, carriers, agents, etc.)."""

    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name="parties",
    )
    branch = models.ForeignKey(
        Branch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="parties",
    )
    code = models.CharField(max_length=64, db_index=True)
    display_name = models.CharField(max_length=255)
    legal_name = models.CharField(max_length=255, blank=True)
    party_role_keys = models.JSONField(
        default=list,
        help_text="List of role keys, e.g. customer, shipper, airline",
    )
    financial_classification = models.CharField(
        max_length=64,
        choices=FinancialClassification.choices,
        default=FinancialClassification.NONE,
        db_index=True,
    )
    currency = models.ForeignKey(
        Currency,
        on_delete=models.PROTECT,
        related_name="parties",
    )
    credit_limit = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=64, blank=True)
    address_line1 = models.CharField(max_length=255, blank=True)
    address_line2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=128, blank=True)
    country = models.CharField(max_length=2, blank=True, help_text="ISO 3166-1 alpha-2")
    postal_code = models.CharField(max_length=32, blank=True)
    tax_id = models.CharField(max_length=64, blank=True)
    registration_number = models.CharField(max_length=64, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        db_table = "foundation_parties"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "code"], name="uniq_party_code_per_tenant"),
        ]
        indexes = [
            models.Index(fields=["tenant", "is_active"]),
            models.Index(fields=["tenant", "display_name"]),
        ]

    def clean(self) -> None:
        allowed = {c.value for c in PartyRoleKey}
        for key in self.party_role_keys:
            if key not in allowed:
                raise ValidationError({"party_role_keys": f"Invalid role key: {key}"})
        if self.currency_id and self.currency.tenant_id != self.tenant_id:
            raise ValidationError({"currency": "Currency must belong to the same tenant."})
        if self.branch_id and self.branch.tenant_id != self.tenant_id:
            raise ValidationError({"branch": "Branch must belong to the same tenant."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.code} — {self.display_name}"


class JobModuleType(models.TextChoices):
    AIR_IMPORT = "air_import", "Air import"
    AIR_EXPORT = "air_export", "Air export"
    SEA_IMPORT = "sea_import", "Sea import"
    SEA_EXPORT = "sea_export", "Sea export"
    CUSTOM_CLEARANCE = "custom_clearance", "Custom clearance"
    WAREHOUSE = "warehouse", "Warehouse"
    TRUCKING = "trucking", "Trucking"


class TradeDirection(models.TextChoices):
    IMPORT = "import", "Import"
    EXPORT = "export", "Export"


class JobStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    OPEN = "open", "Open"
    IN_PROGRESS = "in_progress", "In progress"
    COMPLETED = "completed", "Completed"
    CLOSED = "closed", "Closed"
    CANCELLED = "cancelled", "Cancelled"


class Job(TimestampedModel):
    """Job-centric shipment header shared across freight modules."""

    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name="jobs",
    )
    branch = models.ForeignKey(
        Branch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="jobs",
    )
    job_no = models.CharField(max_length=64, db_index=True)
    module_type = models.CharField(max_length=32, choices=JobModuleType.choices, db_index=True)
    direction = models.CharField(max_length=16, choices=TradeDirection.choices, db_index=True)
    primary_customer = models.ForeignKey(
        Party,
        on_delete=models.PROTECT,
        related_name="jobs_as_customer",
    )
    shipper = models.ForeignKey(
        Party,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="jobs_as_shipper",
    )
    consignee = models.ForeignKey(
        Party,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="jobs_as_consignee",
    )
    origin = models.CharField(max_length=512, blank=True)
    destination = models.CharField(max_length=512, blank=True)
    salesperson = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="jobs_as_salesperson",
    )
    status = models.CharField(
        max_length=32,
        choices=JobStatus.choices,
        default=JobStatus.DRAFT,
        db_index=True,
    )
    opened_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "foundation_jobs"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "job_no"], name="uniq_job_no_per_tenant"),
        ]
        indexes = [
            models.Index(fields=["tenant", "status"]),
            models.Index(fields=["tenant", "module_type"]),
            models.Index(fields=["tenant", "created_at"]),
        ]

    def clean(self) -> None:
        for label, party in (
            ("primary_customer", self.primary_customer),
            ("shipper", self.shipper),
            ("consignee", self.consignee),
        ):
            if party and party.tenant_id != self.tenant_id:
                raise ValidationError({label: "Party must belong to the same tenant as the job."})
        if self.branch_id and self.branch.tenant_id != self.tenant_id:
            raise ValidationError({"branch": "Branch must belong to the same tenant."})
        if self.salesperson_id:
            u = self.salesperson
            if getattr(u, "tenant_id", None) != self.tenant_id:
                raise ValidationError(
                    {"salesperson": "Salesperson must belong to the same tenant."}
                )

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.job_no


class JobStatusHistory(TimestampedModel):
    """Audit trail of job status changes."""

    job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE,
        related_name="status_history",
    )
    from_status = models.CharField(max_length=32, choices=JobStatus.choices)
    to_status = models.CharField(max_length=32, choices=JobStatus.choices)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="job_status_changes",
    )
    note = models.CharField(max_length=512, blank=True)

    class Meta:
        db_table = "foundation_job_status_history"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["job", "created_at"]),
        ]


class JobNumberSequence(TimestampedModel):
    """Per-tenant rolling sequence for job numbering (per module / calendar year)."""

    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name="job_number_sequences",
    )
    module_type = models.CharField(max_length=32, choices=JobModuleType.choices)
    year = models.PositiveIntegerField()
    last_sequence = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "foundation_job_number_sequences"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "module_type", "year"],
                name="uniq_job_seq_tenant_module_year",
            ),
        ]


class DocumentReference(TimestampedModel):
    """Lightweight document metadata attached to jobs or parties."""

    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name="documents",
    )
    job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="documents",
    )
    party = models.ForeignKey(
        Party,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="documents",
    )
    title = models.CharField(max_length=255)
    doc_type = models.CharField(max_length=64, blank=True)
    external_reference = models.CharField(max_length=255, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "foundation_documents"
        indexes = [
            models.Index(fields=["tenant", "job"]),
            models.Index(fields=["tenant", "party"]),
        ]

    def clean(self) -> None:
        if not self.job_id and not self.party_id:
            raise ValidationError("Either job or party must be set.")
        if self.job_id and self.job.tenant_id != self.tenant_id:
            raise ValidationError({"job": "Job belongs to another tenant."})
        if self.party_id and self.party.tenant_id != self.tenant_id:
            raise ValidationError({"party": "Party belongs to another tenant."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)
