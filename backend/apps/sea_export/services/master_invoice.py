"""Master + child invoices for consolidated Sea Export HBLs under one MBL."""

from __future__ import annotations

from decimal import Decimal

from django.db import transaction

from apps.accounts.models import Account
from apps.foundation.models import JobModuleType, Party
from apps.members.models import User
from apps.sea_export.models import SeaExportHBL, SeaExportMBL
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


def create_master_sea_export_invoice(
    *,
    tenant: Tenant,
    user: User,
    mbl: SeaExportMBL,
    customer_party: Party,
    currency,
    exchange_rate: Decimal,
    receivable_account: Account,
    document_date,
    invoice_kind: str = InvoiceKind.LOCAL,
    hbl_lines: list[dict],
) -> tuple[Invoice, list[Invoice]]:
    """
    hbl_lines: [{ hbl_id, revenue_account_id, description?, amount }]
    """

    total = Decimal("0.00")
    for row in hbl_lines:
        amt = Decimal(str(row["amount"]))
        if amt <= 0:
            raise ValueError("Each line amount must be positive.")
        total += amt

    if not hbl_lines:
        raise ValueError("At least one HBL line is required.")

    with transaction.atomic():
        master_no = generate_document_no(
            tenant=tenant,
            kind=OperationalSequenceKind.INVOICE,
            ref_date=document_date,
        )
        master = Invoice.objects.create(
            tenant=tenant,
            job=mbl.job,
            module_type=JobModuleType.SEA_EXPORT,
            customer_party=customer_party,
            invoice_no=master_no,
            document_date=document_date,
            invoice_kind=invoice_kind,
            consolidation_role=InvoiceConsolidationRole.MASTER,
            parent_invoice=None,
            currency=currency,
            exchange_rate=exchange_rate,
            receivable_account=receivable_account,
            narration=f"Master invoice MBL {mbl.mbl_no}",
            status=OperationalDocStatus.DRAFT,
            sea_export_mbl=mbl,
            created_by=user,
            updated_by=user,
        )
        InvoiceLine.objects.create(
            invoice=master,
            line_no=1,
            revenue_account_id=hbl_lines[0]["revenue_account_id"],
            description=f"Consolidated sea freight — MBL {mbl.mbl_no}",
            amount=total,
        )

        children: list[Invoice] = []
        for row in hbl_lines:
            h = SeaExportHBL.objects.select_related("job").get(pk=row["hbl_id"])
            child_no = generate_document_no(
                tenant=tenant,
                kind=OperationalSequenceKind.INVOICE,
                ref_date=document_date,
            )
            amt = Decimal(str(row["amount"]))
            desc = (row.get("description") or f"HBL {h.hbl_no}")[:512]
            child = Invoice.objects.create(
                tenant=tenant,
                job=h.job,
                module_type=JobModuleType.SEA_EXPORT,
                customer_party=customer_party,
                invoice_no=child_no,
                document_date=document_date,
                invoice_kind=invoice_kind,
                consolidation_role=InvoiceConsolidationRole.CONSOLIDATED_CHILD,
                parent_invoice=master,
                currency=currency,
                exchange_rate=exchange_rate,
                receivable_account=receivable_account,
                sea_export_hbl=h,
                sea_export_mbl=mbl,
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
