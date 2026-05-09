"""Financial statement-style reports from ledger facts."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from django.db.models import Sum
from django.db.models.functions import Coalesce

from apps.accounts.models import Account, AccountType, ReportCategory
from apps.accounts.models import AccountingConfig
from apps.foundation.models import Party
from apps.opfinance.models import Invoice, InvoiceLine, OperationalDocStatus

from apps.reporting.services.ledger_util import (
    cumulative_account_net_base,
    fx_variance_rows,
    party_balances_for_accounts,
    period_account_net_movement_base,
)


def _quantize(v: Decimal) -> str:
    return str(v.quantize(Decimal("0.01")))


def balance_sheet(
    *,
    tenant_id: int,
    as_of: date,
    branch_id: int | None = None,
) -> dict[str, Any]:
    balances = cumulative_account_net_base(tenant_id=tenant_id, as_of=as_of, branch_id=branch_id)
    accounts = Account.objects.filter(tenant_id=tenant_id, id__in=list(balances.keys())).select_related()
    id_to_acc = {a.id: a for a in accounts}

    assets: list[dict[str, Any]] = []
    liabilities: list[dict[str, Any]] = []
    equity: list[dict[str, Any]] = []

    total_assets = Decimal("0")
    total_liabilities = Decimal("0")
    total_equity = Decimal("0")

    for aid, net in balances.items():
        if net == 0:
            continue
        acc = id_to_acc.get(aid)
        if not acc:
            continue
        rc = acc.report_category
        at = acc.account_type
        row = {
            "account_id": aid,
            "account_code": acc.code,
            "account_name": acc.name,
            "net_dr_minus_cr": _quantize(net),
        }
        if rc == ReportCategory.BALANCE_SHEET_ASSET or (
            rc == ReportCategory.OTHER and at == AccountType.ASSET
        ):
            assets.append(row)
            total_assets += net
        elif rc == ReportCategory.BALANCE_SHEET_LIABILITY or (
            rc == ReportCategory.OTHER and at == AccountType.LIABILITY
        ):
            liabilities.append(row)
            total_liabilities += -net
        elif rc == ReportCategory.BALANCE_SHEET_EQUITY or (rc == ReportCategory.OTHER and at == AccountType.EQUITY):
            equity.append(row)
            total_equity += -net

    return {
        "as_of": as_of.isoformat(),
        "assets": sorted(assets, key=lambda x: x["account_code"]),
        "liabilities": sorted(liabilities, key=lambda x: x["account_code"]),
        "equity": sorted(equity, key=lambda x: x["account_code"]),
        "total_assets": _quantize(total_assets),
        "total_liabilities": _quantize(total_liabilities),
        "total_equity": _quantize(total_equity),
    }


def profit_and_loss(
    *,
    tenant_id: int,
    date_from: date,
    date_to: date,
    branch_id: int | None = None,
) -> dict[str, Any]:
    movement = period_account_net_movement_base(
        tenant_id=tenant_id, date_from=date_from, date_to=date_to, branch_id=branch_id
    )
    accounts = Account.objects.filter(tenant_id=tenant_id, id__in=movement.keys()).values(
        "id", "code", "name", "report_category"
    )
    id_to_acc = {a["id"]: a for a in accounts}

    revenue_total = Decimal("0")
    expense_total = Decimal("0")
    revenue_lines: list[dict[str, Any]] = []
    expense_lines: list[dict[str, Any]] = []

    for aid, net in movement.items():
        if net == 0:
            continue
        acc = id_to_acc.get(aid)
        if not acc:
            continue
        rc = acc["report_category"]
        row = {
            "account_id": aid,
            "account_code": acc["code"],
            "account_name": acc["name"],
            "movement": _quantize(net),
        }
        if rc == ReportCategory.PNL_REVENUE:
            revenue_lines.append(row)
            revenue_total += -net
        elif rc == ReportCategory.PNL_EXPENSE:
            expense_lines.append(row)
            expense_total += net

    net_income = revenue_total - expense_total
    return {
        "date_from": date_from.isoformat(),
        "date_to": date_to.isoformat(),
        "revenue_lines": sorted(revenue_lines, key=lambda x: x["account_code"]),
        "expense_lines": sorted(expense_lines, key=lambda x: x["account_code"]),
        "total_revenue": _quantize(revenue_total),
        "total_expense": _quantize(expense_total),
        "net_income": _quantize(net_income),
    }


def cash_flow_basic(
    *,
    tenant_id: int,
    date_from: date,
    date_to: date,
    branch_id: int | None = None,
) -> dict[str, Any]:
    movement = period_account_net_movement_base(
        tenant_id=tenant_id, date_from=date_from, date_to=date_to, branch_id=branch_id
    )
    cash_account_ids = list(
        Account.objects.filter(tenant_id=tenant_id, report_category=ReportCategory.CASH_BANK).values_list(
            "id", flat=True
        )
    )
    inflow = Decimal("0")
    outflow = Decimal("0")
    lines: list[dict[str, Any]] = []
    acc_map = {
        a.id: a
        for a in Account.objects.filter(tenant_id=tenant_id, id__in=cash_account_ids).only(
            "id", "code", "name"
        )
    }
    for aid in cash_account_ids:
        net = movement.get(aid, Decimal("0"))
        if net == 0:
            continue
        acc = acc_map.get(aid)
        if not acc:
            continue
        if net > 0:
            inflow += net
        else:
            outflow -= net
        lines.append(
            {
                "account_id": aid,
                "account_code": acc.code,
                "account_name": acc.name,
                "net_movement": _quantize(net),
            }
        )
    net_change = inflow - outflow
    return {
        "date_from": date_from.isoformat(),
        "date_to": date_to.isoformat(),
        "cash_accounts": sorted(lines, key=lambda x: x["account_code"]),
        "total_inflow": _quantize(inflow),
        "total_outflow": _quantize(outflow),
        "net_change": _quantize(net_change),
    }


def outstanding_balances(
    *,
    tenant_id: int,
    as_of: date,
    branch_id: int | None = None,
    party_id: int | None = None,
) -> dict[str, Any]:
    """Receivable / payable style balances using GL accounts linked to parties."""
    ar_accounts = list(
        Account.objects.filter(
            tenant_id=tenant_id,
            account_type=AccountType.ASSET,
            linked_party_id__isnull=False,
            is_active=True,
        ).values_list("id", flat=True)
    )
    ap_accounts = list(
        Account.objects.filter(
            tenant_id=tenant_id,
            account_type=AccountType.LIABILITY,
            linked_party_id__isnull=False,
            is_active=True,
        ).values_list("id", flat=True)
    )

    receivable_lines: list[dict[str, Any]] = []
    payable_lines: list[dict[str, Any]] = []

    if ar_accounts:
        bal_ar = party_balances_for_accounts(
            tenant_id=tenant_id, as_of=as_of, account_ids=list(ar_accounts), branch_id=branch_id
        )
        parties = Party.objects.filter(tenant_id=tenant_id, pk__in=bal_ar.keys()).values("id", "display_name", "code")
        pmap = {p["id"]: p for p in parties}
        for pid, net in bal_ar.items():
            if party_id and pid != party_id:
                continue
            if net == 0:
                continue
            p = pmap.get(pid)
            receivable_lines.append(
                {
                    "party_id": pid,
                    "party_code": p["code"] if p else "",
                    "party_name": p["display_name"] if p else "",
                    "balance": _quantize(net),
                    "kind": "receivable",
                }
            )

    if ap_accounts:
        bal_ap = party_balances_for_accounts(
            tenant_id=tenant_id, as_of=as_of, account_ids=list(ap_accounts), branch_id=branch_id
        )
        parties = Party.objects.filter(tenant_id=tenant_id, pk__in=bal_ap.keys()).values("id", "display_name", "code")
        pmap = {p["id"]: p for p in parties}
        for pid, net in bal_ap.items():
            if party_id and pid != party_id:
                continue
            if net == 0:
                continue
            p = pmap.get(pid)
            payable_lines.append(
                {
                    "party_id": pid,
                    "party_code": p["code"] if p else "",
                    "party_name": p["display_name"] if p else "",
                    "balance": _quantize(-net if net < 0 else net),
                    "kind": "payable",
                }
            )

    return {
        "as_of": as_of.isoformat(),
        "receivables": receivable_lines,
        "payables": payable_lines,
        "note": "Balances are net ledger (base currency) on party-linked AR/AP style accounts.",
    }


def aging_receivables(
    *,
    tenant_id: int,
    as_of: date,
    customer_id: int | None = None,
) -> dict[str, Any]:
    """Posted invoice totals bucketed by age of invoice date (proxy for AR aging)."""
    qs = Invoice.objects.filter(tenant_id=tenant_id, status=OperationalDocStatus.POSTED, document_date__lte=as_of)
    if customer_id:
        qs = qs.filter(customer_party_id=customer_id)

    line_totals = (
        InvoiceLine.objects.filter(invoice__in=qs)
        .values("invoice_id")
        .annotate(total_base=Coalesce(Sum("amount_base"), Decimal("0")))
    )
    inv_totals = {row["invoice_id"]: row["total_base"] for row in line_totals}

    buckets = {"current": Decimal("0"), "30": Decimal("0"), "60": Decimal("0"), "90": Decimal("0"), "90_plus": Decimal("0")}

    today = as_of
    for inv in qs.only("id", "document_date", "invoice_no", "customer_party_id"):
        amt = inv_totals.get(inv.id, Decimal("0"))
        if amt == 0:
            continue
        age = (today - inv.document_date).days
        if age <= 0:
            k = "current"
        elif age <= 30:
            k = "30"
        elif age <= 60:
            k = "60"
        elif age <= 90:
            k = "90"
        else:
            k = "90_plus"
        buckets[k] += amt

    return {
        "as_of": as_of.isoformat(),
        "buckets": {k: _quantize(v) for k, v in buckets.items()},
        "disclaimer": "Based on posted invoice line totals by invoice date; settlement status not applied.",
    }


def exchange_gain_loss_report(
    *,
    tenant_id: int,
    date_from: date,
    date_to: date,
    branch_id: int | None = None,
) -> dict[str, Any]:
    cfg = AccountingConfig.objects.filter(tenant_id=tenant_id).select_related("base_currency").first()
    rows = fx_variance_rows(
        tenant_id=tenant_id, date_from=date_from, date_to=date_to, branch_id=branch_id
    )
    return {
        "date_from": date_from.isoformat(),
        "date_to": date_to.isoformat(),
        "base_currency_code": cfg.base_currency.code if cfg else None,
        "rows": rows,
        "note": "Lists non-base-currency ledger lines with doc vs base amounts for FX review.",
    }


def budget_variance_placeholder() -> dict[str, Any]:
    return {
        "status": "placeholder",
        "message": "Budget module is not implemented. Connect budget versions and period targets to enable variance.",
    }
