"""Data integrity checks for accounting."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.db.models import Sum

from apps.accounts.models import LedgerEntry, Voucher, VoucherStatus


def unbalanced_posted_vouchers(*, tenant_id: int) -> list[dict[str, Any]]:
    """Posted vouchers whose ledger entries do not balance in base currency."""
    bad: list[dict[str, Any]] = []
    v_ids = (
        Voucher.objects.filter(tenant_id=tenant_id, status=VoucherStatus.POSTED)
        .order_by("-id")
        .values_list("id", flat=True)[:2000]
    )
    for vid in v_ids:
        agg = LedgerEntry.objects.filter(voucher_id=vid).aggregate(
            sdr=Sum("amount_base_debit"),
            scr=Sum("amount_base_credit"),
        )
        dr = agg["sdr"] or Decimal("0")
        cr = agg["scr"] or Decimal("0")
        if dr != cr:
            v = Voucher.objects.filter(pk=vid).only("voucher_no", "voucher_date").first()
            bad.append(
                {
                    "voucher_id": vid,
                    "voucher_no": v.voucher_no if v else "",
                    "voucher_date": v.voucher_date.isoformat() if v else "",
                    "total_debit_base": str(dr),
                    "total_credit_base": str(cr),
                }
            )
    return bad
