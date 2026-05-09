"""Voucher posting and reversal (creates immutable ledger entries)."""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.accounts.models import (
    AccountingAuditAction,
    AccountingAuditLog,
    LedgerEntry,
    Voucher,
    VoucherLine,
    VoucherStatus,
    VoucherType,
)
from apps.accounts.services.period import assert_voucher_date_allowed
from apps.accounts.services.voucher_number import generate_voucher_no

if TYPE_CHECKING:
    from django.contrib.auth.models import AbstractUser


def _line_base_amounts(line: VoucherLine, base_currency_id: int) -> tuple[Decimal, Decimal]:
    """Return (base_debit, base_credit) for a line."""
    rate = line.exchange_rate
    bd = (line.debit * rate).quantize(Decimal("0.01"))
    bc = (line.credit * rate).quantize(Decimal("0.01"))
    if line.currency_id == base_currency_id:
        if rate != Decimal("1"):
            raise ValidationError(
                {"lines": f"Line {line.line_no}: exchange rate must be 1 for base currency."},
            )
    else:
        if rate <= 0:
            raise ValidationError(
                {"lines": f"Line {line.line_no}: exchange rate must be positive for foreign currency."},
            )
    return bd, bc


def validate_voucher_balanced(voucher: Voucher, base_currency_id: int) -> None:
    """Ensure debits equal credits in base currency and lines are valid."""
    lines = list(voucher.lines.all().order_by("line_no"))
    if not lines:
        raise ValidationError({"lines": "At least one voucher line is required."})

    total_bd = Decimal("0")
    total_bc = Decimal("0")
    for line in lines:
        if not line.account_id:
            raise ValidationError({"lines": f"Line {line.line_no}: account is required."})
        if not line.currency_id:
            raise ValidationError({"lines": f"Line {line.line_no}: currency is required."})
        if line.account.is_locked:
            raise ValidationError({"lines": f"Line {line.line_no}: account is locked."})
        if not line.account.is_active:
            raise ValidationError({"lines": f"Line {line.line_no}: account is inactive."})
        bd, bc = _line_base_amounts(line, base_currency_id)
        total_bd += bd
        total_bc += bc
        if line.debit > 0 and line.credit > 0:
            raise ValidationError({"lines": f"Line {line.line_no}: cannot have both debit and credit."})
        if line.debit == 0 and line.credit == 0:
            raise ValidationError({"lines": f"Line {line.line_no}: debit or credit required."})

    if total_bd != total_bc:
        raise ValidationError(
            {"lines": f"Voucher is not balanced in base currency (debit {total_bd} ≠ credit {total_bc})."},
        )


def post_voucher(*, voucher: Voucher, user: AbstractUser | None) -> Voucher:
    """Post draft voucher: validate, write ledger entries, lock voucher."""
    if voucher.status != VoucherStatus.DRAFT:
        raise ValidationError({"status": "Only draft vouchers can be posted."})

    cfg = assert_voucher_date_allowed(tenant_id=voucher.tenant_id, voucher_date=voucher.voucher_date)
    base_id = cfg.base_currency_id

    validate_voucher_balanced(voucher, base_id)

    with transaction.atomic():
        voucher = Voucher.objects.select_for_update().get(pk=voucher.pk)
        if voucher.status != VoucherStatus.DRAFT:
            raise ValidationError({"status": "Voucher is no longer draft."})

        lines = list(voucher.lines.select_related("account", "currency").order_by("line_no"))
        for line in lines:
            bd, bc = _line_base_amounts(line, base_id)
            line.amount_base_debit = bd
            line.amount_base_credit = bc
            line.save(update_fields=["amount_base_debit", "amount_base_credit", "updated_at"])

            LedgerEntry.objects.create(
                tenant_id=voucher.tenant_id,
                voucher=voucher,
                voucher_line=line,
                entry_date=voucher.voucher_date,
                account=line.account,
                party=line.party,
                job=line.job,
                currency=line.currency,
                exchange_rate=line.exchange_rate,
                debit=line.debit,
                credit=line.credit,
                amount_base_debit=bd,
                amount_base_credit=bc,
            )

        voucher.status = VoucherStatus.POSTED
        voucher.posted_at = timezone.now()
        voucher.posted_by = user
        voucher.save(update_fields=["status", "posted_at", "posted_by", "updated_at"])

        AccountingAuditLog.objects.create(
            tenant_id=voucher.tenant_id,
            user=user,
            action=AccountingAuditAction.VOUCHER_POSTED,
            object_type="voucher",
            object_id=voucher.pk,
            payload={"voucher_no": voucher.voucher_no},
        )

    return voucher


def reverse_voucher(*, voucher: Voucher, user: AbstractUser | None, narration: str = "") -> Voucher:
    """Create and post a reversing voucher for a posted voucher."""
    if voucher.status != VoucherStatus.POSTED:
        raise ValidationError({"status": "Only posted vouchers can be reversed."})

    rev_date = timezone.now().date()
    assert_voucher_date_allowed(tenant_id=voucher.tenant_id, voucher_date=rev_date)

    with transaction.atomic():
        rev = Voucher.objects.create(
            tenant=voucher.tenant,
            branch=voucher.branch,
            voucher_type=VoucherType.JV,
            voucher_no=generate_voucher_no(
                tenant=voucher.tenant,
                voucher_type=VoucherType.JV,
                ref_date=rev_date,
            ),
            voucher_date=rev_date,
            reference_no=f"REV-{voucher.voucher_no}",
            narration=narration or f"Reversal of {voucher.voucher_no}",
            status=VoucherStatus.DRAFT,
            reversed_from=voucher,
        )

        for line in voucher.lines.order_by("line_no"):
            VoucherLine.objects.create(
                voucher=rev,
                line_no=line.line_no,
                account=line.account,
                party=line.party,
                job=line.job,
                currency=line.currency,
                exchange_rate=line.exchange_rate,
                debit=line.credit,
                credit=line.debit,
            )

        post_voucher(voucher=rev, user=user)

        voucher.status = VoucherStatus.REVERSED
        voucher.save(update_fields=["status", "updated_at"])

        AccountingAuditLog.objects.create(
            tenant_id=voucher.tenant_id,
            user=user,
            action=AccountingAuditAction.VOUCHER_REVERSED,
            object_type="voucher",
            object_id=voucher.pk,
            payload={"reversal_voucher_id": rev.pk, "reversal_voucher_no": rev.voucher_no},
        )

    return rev
