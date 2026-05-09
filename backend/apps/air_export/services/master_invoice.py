"""Create consolidated master + child invoices for multiple export HAWBs."""

from __future__ import annotations

from decimal import Decimal

from django.db import transaction

from apps.accounts.models import Account
from apps.air_export.models import AirExportHAWB, AirExportMAWB
from apps.foundation.models import JobModuleType, Party
from apps.members.models import User
from apps.opfinance.models import (
    Invoice,
    InvoiceConsolidationRole,
    InvoiceKind,
    InvoiceLine,
    OperationalDocStatus,
    OperationalSequenceKind,
)
from apps.opfinance.services.numbers import generate_document_no
from apps.tenants.models import Tenant


def create_master_air_export_invoice(
    *,
    tenant: Tenant,
    user: User,
    mawb: AirExportMAWB,
    customer_party: Party,
    currency,
    exchange_rate: Decimal,
    receivable_account: Account,
    document_date,
    invoice_kind: str = InvoiceKind.LOCAL,
    hawb_lines: list[dict],
) -> tuple[Invoice, list[Invoice]]:
    """
    hawb_lines: [{ hawb_id, revenue_account_id, description?, amount }]
    """

    total = Decimal("0.00")
    for row in hawb_lines:
        amt = Decimal(str(row["amount"]))
        if amt <= 0:
            raise ValueError("Each line amount must be positive.")
        total += amt

    if not hawb_lines:
        raise ValueError("At least one HAWB line is required.")

    with transaction.atomic():
        master_no = generate_document_no(
            tenant=tenant,
            kind=OperationalSequenceKind.INVOICE,
            ref_date=document_date,
        )
        master = Invoice.objects.create(
            tenant=tenant,
            job=mawb.job,
            module_type=JobModuleType.AIR_EXPORT,
            customer_party=customer_party,
            invoice_no=master_no,
            document_date=document_date,
            invoice_kind=invoice_kind,
            consolidation_role=InvoiceConsolidationRole.MASTER,
            parent_invoice=None,
            currency=currency,
            exchange_rate=exchange_rate,
            receivable_account=receivable_account,
            narration=f"Master invoice MAWB {mawb.mawb_no}",
            status=OperationalDocStatus.DRAFT,
            air_export_mawb=mawb,
            created_by=user,
            updated_by=user,
        )
        InvoiceLine.objects.create(
            invoice=master,
            line_no=1,
            revenue_account_id=hawb_lines[0]["revenue_account_id"],
            description=f"Consolidated export charges — MAWB {mawb.mawb_no}",
            amount=total,
        )

        children: list[Invoice] = []
        for row in hawb_lines:
            h = AirExportHAWB.objects.select_related("job").get(pk=row["hawb_id"])
            child_no = generate_document_no(
                tenant=tenant,
                kind=OperationalSequenceKind.INVOICE,
                ref_date=document_date,
            )
            amt = Decimal(str(row["amount"]))
            desc = (row.get("description") or f"HAWB {h.hawb_no}")[:512]
            child = Invoice.objects.create(
                tenant=tenant,
                job=h.job,
                module_type=JobModuleType.AIR_EXPORT,
                customer_party=customer_party,
                invoice_no=child_no,
                document_date=document_date,
                invoice_kind=invoice_kind,
                consolidation_role=InvoiceConsolidationRole.CONSOLIDATED_CHILD,
                parent_invoice=master,
                currency=currency,
                exchange_rate=exchange_rate,
                receivable_account=receivable_account,
                air_export_hawb=h,
                air_export_mawb=mawb,
                narration=desc,
                status=OperationalDocStatus.DRAFT,
                created_by=user,
                updated_by=user,
            )
            InvoiceLine.objects.create(
                invoice=child,
                line_no=1,
                revenue_account_id=row["revenue_account_id"],
                description=desc,
                amount=amt,
            )
            children.append(child)

    return master, children
