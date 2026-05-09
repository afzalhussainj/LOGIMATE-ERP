"""Read-side selectors for ledger and trial balance."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.db.models import DecimalField, Sum, Value
from django.db.models.functions import Coalesce

from apps.accounts.models import LedgerEntry


def ledger_report(
    *,
    tenant_id: int,
    date_from,
    date_to,
    account_id: int | None = None,
    party_id: int | None = None,
    job_id: int | None = None,
    branch_id: int | None = None,
    currency_id: int | None = None,
) -> list[dict[str, Any]]:
    qs = LedgerEntry.objects.filter(
        tenant_id=tenant_id,
        entry_date__gte=date_from,
        entry_date__lte=date_to,
    ).select_related("account", "party", "job", "currency", "voucher")
    if account_id:
        qs = qs.filter(account_id=account_id)
    if party_id:
        qs = qs.filter(party_id=party_id)
    if job_id:
        qs = qs.filter(job_id=job_id)
    if currency_id:
        qs = qs.filter(currency_id=currency_id)
    if branch_id:
        qs = qs.filter(voucher__branch_id=branch_id)

    rows = []
    for e in qs.order_by("entry_date", "id"):
        rows.append(
            {
                "id": e.id,
                "entry_date": e.entry_date.isoformat(),
                "voucher_id": e.voucher_id,
                "voucher_no": e.voucher.voucher_no,
                "account_id": e.account_id,
                "account_code": e.account.code,
                "account_name": e.account.name,
                "party_id": e.party_id,
                "party_name": e.party.display_name if e.party_id else None,
                "job_id": e.job_id,
                "job_no": e.job.job_no if e.job_id else None,
                "currency_code": e.currency.code,
                "exchange_rate": str(e.exchange_rate),
                "debit": str(e.debit),
                "credit": str(e.credit),
                "amount_base_debit": str(e.amount_base_debit),
                "amount_base_credit": str(e.amount_base_credit),
            }
        )
    return rows


def trial_balance(
    *,
    tenant_id: int,
    date_from,
    date_to,
    branch_id: int | None = None,
) -> list[dict[str, Any]]:
    qs = LedgerEntry.objects.filter(
        tenant_id=tenant_id,
        entry_date__gte=date_from,
        entry_date__lte=date_to,
    )
    if branch_id:
        qs = qs.filter(voucher__branch_id=branch_id)

    agg = (
        qs.values("account_id", "account__code", "account__name")
        .annotate(
            debit_total=Coalesce(
                Sum("amount_base_debit"),
                Value(Decimal("0")),
                output_field=DecimalField(max_digits=24, decimal_places=2),
            ),
            credit_total=Coalesce(
                Sum("amount_base_credit"),
                Value(Decimal("0")),
                output_field=DecimalField(max_digits=24, decimal_places=2),
            ),
        )
        .order_by("account__code")
    )

    out = []
    for row in agg:
        dr = row["debit_total"] or Decimal("0")
        cr = row["credit_total"] or Decimal("0")
        out.append(
            {
                "account_id": row["account_id"],
                "account_code": row["account__code"],
                "account_name": row["account__name"],
                "debit_total": str(dr.quantize(Decimal("0.01"))),
                "credit_total": str(cr.quantize(Decimal("0.01"))),
                "balance": str((dr - cr).quantize(Decimal("0.01"))),
            }
        )
    return out
