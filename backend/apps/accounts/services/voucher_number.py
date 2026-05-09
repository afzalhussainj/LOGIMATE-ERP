"""Atomic voucher number generation per tenant, type, and calendar year."""

from __future__ import annotations

from datetime import date

from django.db import transaction

from apps.accounts.models import VoucherNumberSequence, VoucherType

_PREFIX: dict[str, str] = {
    VoucherType.JV: "JV",
    VoucherType.BPV: "BPV",
    VoucherType.BRV: "BRV",
    VoucherType.CPV: "CPV",
    VoucherType.CRV: "CRV",
    VoucherType.BANK_BOOK: "BB",
    VoucherType.CASH_BOOK: "CB",
}


def generate_voucher_no(*, tenant, voucher_type: str, ref_date: date | None = None) -> str:
    d = ref_date or date.today()
    year = d.year
    prefix = _PREFIX.get(voucher_type, "VO")

    with transaction.atomic():
        try:
            seq_row = VoucherNumberSequence.objects.select_for_update().get(
                tenant=tenant,
                voucher_type=voucher_type,
                year=year,
            )
        except VoucherNumberSequence.DoesNotExist:
            VoucherNumberSequence.objects.create(
                tenant=tenant,
                voucher_type=voucher_type,
                year=year,
                last_sequence=0,
            )
            seq_row = VoucherNumberSequence.objects.select_for_update().get(
                tenant=tenant,
                voucher_type=voucher_type,
                year=year,
            )
        seq_row.last_sequence += 1
        seq_row.save(update_fields=["last_sequence", "updated_at"])
        seq = seq_row.last_sequence

    return f"{prefix}-{year}-{seq:05d}"
