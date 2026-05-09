"""Ledger aggregation helpers (base currency)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from django.db.models import Sum

from apps.accounts.models import LedgerEntry


def cumulative_account_net_base(
    *,
    tenant_id: int,
    as_of: date,
    branch_id: int | None = None,
    currency_id: int | None = None,
) -> dict[int, Decimal]:
    """Per account: sum(debit base) - sum(credit base) for entries on or before as_of."""
    qs = LedgerEntry.objects.filter(tenant_id=tenant_id, entry_date__lte=as_of)
    if branch_id:
        qs = qs.filter(voucher__branch_id=branch_id)
    if currency_id:
        qs = qs.filter(currency_id=currency_id)
    rows = qs.values("account_id").annotate(
        sdr=Sum("amount_base_debit"),
        scr=Sum("amount_base_credit"),
    )
    out: dict[int, Decimal] = {}
    for r in rows:
        dr = r["sdr"] or Decimal("0")
        cr = r["scr"] or Decimal("0")
        out[r["account_id"]] = dr - cr
    return out


def period_account_net_movement_base(
    *,
    tenant_id: int,
    date_from: date,
    date_to: date,
    branch_id: int | None = None,
) -> dict[int, Decimal]:
    qs = LedgerEntry.objects.filter(
        tenant_id=tenant_id,
        entry_date__gte=date_from,
        entry_date__lte=date_to,
    )
    if branch_id:
        qs = qs.filter(voucher__branch_id=branch_id)
    rows = qs.values("account_id").annotate(
        sdr=Sum("amount_base_debit"),
        scr=Sum("amount_base_credit"),
    )
    out: dict[int, Decimal] = {}
    for r in rows:
        dr = r["sdr"] or Decimal("0")
        cr = r["scr"] or Decimal("0")
        out[r["account_id"]] = dr - cr
    return out


def party_balances_for_accounts(
    *,
    tenant_id: int,
    as_of: date,
    account_ids: list[int],
    branch_id: int | None = None,
) -> dict[int, Decimal]:
    """Sum ledger net (dr-cr) grouped by party_id for given accounts."""
    qs = LedgerEntry.objects.filter(
        tenant_id=tenant_id,
        entry_date__lte=as_of,
        account_id__in=account_ids,
        party_id__isnull=False,
    )
    if branch_id:
        qs = qs.filter(voucher__branch_id=branch_id)
    rows = qs.values("party_id").annotate(
        sdr=Sum("amount_base_debit"),
        scr=Sum("amount_base_credit"),
    )
    out: dict[int, Decimal] = {}
    for r in rows:
        dr = r["sdr"] or Decimal("0")
        cr = r["scr"] or Decimal("0")
        out[r["party_id"]] = dr - cr
    return out


def fx_variance_rows(
    *,
    tenant_id: int,
    date_from: date,
    date_to: date,
    branch_id: int | None = None,
) -> list[dict[str, Any]]:
    """Approximate FX exposure: lines where document currency movement differs from base movement."""
    qs = LedgerEntry.objects.filter(
        tenant_id=tenant_id,
        entry_date__gte=date_from,
        entry_date__lte=date_to,
    ).select_related("account", "currency", "voucher")
    if branch_id:
        qs = qs.filter(voucher__branch_id=branch_id)
    from apps.accounts.models import AccountingConfig

    cfg = AccountingConfig.objects.filter(tenant_id=tenant_id).first()
    base_id = cfg.base_currency_id if cfg else None

    rows: list[dict[str, Any]] = []
    for e in qs[:5000]:
        if base_id and e.currency_id == base_id:
            continue
        doc_net = e.debit - e.credit
        base_net = e.amount_base_debit - e.amount_base_credit
        rows.append(
            {
                "ledger_entry_id": e.id,
                "entry_date": e.entry_date.isoformat(),
                "voucher_id": e.voucher_id,
                "voucher_no": e.voucher.voucher_no,
                "account_code": e.account.code,
                "currency_code": e.currency.code,
                "exchange_rate": str(e.exchange_rate),
                "amount_doc_net": str(doc_net.quantize(Decimal("0.01"))),
                "amount_base_net": str(base_net.quantize(Decimal("0.01"))),
            }
        )
    return rows
