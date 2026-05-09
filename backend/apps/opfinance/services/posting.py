"""Post operational documents by generating balanced JV vouchers (atomic + auditable)."""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING

from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.accounts.models import (
    AccountingAuditAction,
    AccountingAuditLog,
    Voucher,
    VoucherLine,
    VoucherStatus,
    VoucherType,
)
from apps.accounts.services.period import assert_voucher_date_allowed
from apps.accounts.services.posting import post_voucher, reverse_voucher
from apps.accounts.services.voucher_number import generate_voucher_no
from apps.opfinance.models import (
    CreditNote,
    CreditNoteLine,
    DebitNote,
    DebitNoteLine,
    Expense,
    ExpenseLine,
    Invoice,
    InvoiceLine,
    OperationalDocStatus,
)

if TYPE_CHECKING:
    from django.contrib.auth.models import AbstractUser


def _quantize_base(amount: Decimal, rate: Decimal) -> Decimal:
    return (amount * rate).quantize(Decimal("0.01"))


def _validate_fx(*, currency_id: int, base_currency_id: int, rate: Decimal) -> None:
    if currency_id == base_currency_id:
        if rate != Decimal("1"):
            raise ValidationError({"exchange_rate": "Exchange rate must be 1 when document currency is base currency."})
    elif rate <= 0:
        raise ValidationError({"exchange_rate": "Exchange rate must be positive for foreign currency."})


def _reject_bad_account(label: str, account) -> None:
    if account.is_locked:
        raise ValidationError({label: f"Account {account.code} is locked."})
    if not account.is_active:
        raise ValidationError({label: f"Account {account.code} is inactive."})


def _audit(*, tenant_id: int, user, action: str, object_type: str, object_id: int, payload: dict) -> None:
    AccountingAuditLog.objects.create(
        tenant_id=tenant_id,
        user=user,
        action=action,
        object_type=object_type,
        object_id=object_id,
        payload=payload,
    )


def post_expense(*, expense: Expense, user: AbstractUser | None) -> Expense:
    if expense.status != OperationalDocStatus.DRAFT:
        raise ValidationError({"status": "Only draft expenses can be posted."})

    cfg = assert_voucher_date_allowed(tenant_id=expense.tenant_id, voucher_date=expense.document_date)
    base_id = cfg.base_currency_id
    _validate_fx(currency_id=expense.currency_id, base_currency_id=base_id, rate=expense.exchange_rate)

    _reject_bad_account("payable_account", expense.payable_account)

    lines = list(expense.lines.select_related("expense_account").order_by("line_no"))
    if not lines:
        raise ValidationError({"lines": "At least one expense line is required."})

    for ln in lines:
        _reject_bad_account("expense_account", ln.expense_account)

    total_orig = sum((ln.amount for ln in lines), Decimal("0"))

    with transaction.atomic():
        expense = Expense.objects.select_for_update().get(pk=expense.pk)
        if expense.status != OperationalDocStatus.DRAFT:
            raise ValidationError({"status": "Expense is no longer draft."})

        voucher = Voucher.objects.create(
            tenant_id=expense.tenant_id,
            branch=expense.branch,
            voucher_type=VoucherType.JV,
            voucher_no=generate_voucher_no(
                tenant=expense.tenant,
                voucher_type=VoucherType.JV,
                ref_date=expense.document_date,
            ),
            voucher_date=expense.document_date,
            reference_no=expense.expense_no,
            narration=(expense.narration or f"Expense {expense.expense_no}")[:1024],
            status=VoucherStatus.DRAFT,
        )

        n = 1
        for ln in lines:
            VoucherLine.objects.create(
                voucher=voucher,
                line_no=n,
                account=ln.expense_account,
                party=expense.vendor_party,
                job=expense.job,
                currency=expense.currency,
                exchange_rate=expense.exchange_rate,
                debit=ln.amount,
                credit=Decimal("0"),
            )
            n += 1

        VoucherLine.objects.create(
            voucher=voucher,
            line_no=n,
            account=expense.payable_account,
            party=expense.vendor_party,
            job=expense.job,
            currency=expense.currency,
            exchange_rate=expense.exchange_rate,
            debit=Decimal("0"),
            credit=total_orig,
        )

        post_voucher(voucher=voucher, user=user)

        for ln in lines:
            ab = _quantize_base(ln.amount, expense.exchange_rate)
            ExpenseLine.objects.filter(pk=ln.pk).update(amount_base=ab)

        expense.posted_voucher = voucher
        expense.status = OperationalDocStatus.POSTED
        expense.updated_by = user
        expense.save(update_fields=["posted_voucher_id", "status", "updated_by", "updated_at"])

        _audit(
            tenant_id=expense.tenant_id,
            user=user,
            action=AccountingAuditAction.EXPENSE_POSTED,
            object_type="expense",
            object_id=expense.pk,
            payload={"expense_no": expense.expense_no, "voucher_no": voucher.voucher_no},
        )

    return expense


def post_invoice(*, invoice: Invoice, user: AbstractUser | None) -> Invoice:
    if invoice.status != OperationalDocStatus.DRAFT:
        raise ValidationError({"status": "Only draft invoices can be posted."})

    cfg = assert_voucher_date_allowed(tenant_id=invoice.tenant_id, voucher_date=invoice.document_date)
    base_id = cfg.base_currency_id
    _validate_fx(currency_id=invoice.currency_id, base_currency_id=base_id, rate=invoice.exchange_rate)

    _reject_bad_account("receivable_account", invoice.receivable_account)

    lines = list(invoice.lines.select_related("revenue_account").order_by("line_no"))
    if not lines:
        raise ValidationError({"lines": "At least one invoice line is required."})

    for ln in lines:
        _reject_bad_account("revenue_account", ln.revenue_account)

    total_orig = sum((ln.amount for ln in lines), Decimal("0"))

    with transaction.atomic():
        invoice = Invoice.objects.select_for_update().get(pk=invoice.pk)
        if invoice.status != OperationalDocStatus.DRAFT:
            raise ValidationError({"status": "Invoice is no longer draft."})

        voucher = Voucher.objects.create(
            tenant_id=invoice.tenant_id,
            branch=invoice.branch,
            voucher_type=VoucherType.JV,
            voucher_no=generate_voucher_no(
                tenant=invoice.tenant,
                voucher_type=VoucherType.JV,
                ref_date=invoice.document_date,
            ),
            voucher_date=invoice.document_date,
            reference_no=invoice.invoice_no,
            narration=(invoice.narration or f"Invoice {invoice.invoice_no}")[:1024],
            status=VoucherStatus.DRAFT,
        )

        n = 1
        for ln in lines:
            VoucherLine.objects.create(
                voucher=voucher,
                line_no=n,
                account=ln.revenue_account,
                party=invoice.customer_party,
                job=invoice.job,
                currency=invoice.currency,
                exchange_rate=invoice.exchange_rate,
                debit=Decimal("0"),
                credit=ln.amount,
            )
            n += 1

        VoucherLine.objects.create(
            voucher=voucher,
            line_no=n,
            account=invoice.receivable_account,
            party=invoice.customer_party,
            job=invoice.job,
            currency=invoice.currency,
            exchange_rate=invoice.exchange_rate,
            debit=total_orig,
            credit=Decimal("0"),
        )

        post_voucher(voucher=voucher, user=user)

        for ln in lines:
            ab = _quantize_base(ln.amount, invoice.exchange_rate)
            InvoiceLine.objects.filter(pk=ln.pk).update(amount_base=ab)

        invoice.posted_voucher = voucher
        invoice.status = OperationalDocStatus.POSTED
        invoice.updated_by = user
        invoice.save(update_fields=["posted_voucher_id", "status", "updated_by", "updated_at"])

        _audit(
            tenant_id=invoice.tenant_id,
            user=user,
            action=AccountingAuditAction.INVOICE_POSTED,
            object_type="invoice",
            object_id=invoice.pk,
            payload={"invoice_no": invoice.invoice_no, "voucher_no": voucher.voucher_no},
        )

    return invoice


def post_debit_note(*, debit_note: DebitNote, user: AbstractUser | None) -> DebitNote:
    if debit_note.status != OperationalDocStatus.DRAFT:
        raise ValidationError({"status": "Only draft debit notes can be posted."})

    cfg = assert_voucher_date_allowed(tenant_id=debit_note.tenant_id, voucher_date=debit_note.document_date)
    base_id = cfg.base_currency_id
    _validate_fx(currency_id=debit_note.currency_id, base_currency_id=base_id, rate=debit_note.exchange_rate)

    _reject_bad_account("receivable_account", debit_note.receivable_account)

    lines = list(debit_note.lines.select_related("revenue_account").order_by("line_no"))
    if not lines:
        raise ValidationError({"lines": "At least one line is required."})

    for ln in lines:
        _reject_bad_account("revenue_account", ln.revenue_account)

    total_orig = sum((ln.amount for ln in lines), Decimal("0"))

    with transaction.atomic():
        debit_note = DebitNote.objects.select_for_update().get(pk=debit_note.pk)
        if debit_note.status != OperationalDocStatus.DRAFT:
            raise ValidationError({"status": "Debit note is no longer draft."})

        voucher = Voucher.objects.create(
            tenant_id=debit_note.tenant_id,
            branch=debit_note.branch,
            voucher_type=VoucherType.JV,
            voucher_no=generate_voucher_no(
                tenant=debit_note.tenant,
                voucher_type=VoucherType.JV,
                ref_date=debit_note.document_date,
            ),
            voucher_date=debit_note.document_date,
            reference_no=debit_note.note_no,
            narration=(debit_note.narration or f"Debit note {debit_note.note_no}")[:1024],
            status=VoucherStatus.DRAFT,
        )

        n = 1
        for ln in lines:
            VoucherLine.objects.create(
                voucher=voucher,
                line_no=n,
                account=ln.revenue_account,
                party=debit_note.customer_party,
                job=debit_note.job,
                currency=debit_note.currency,
                exchange_rate=debit_note.exchange_rate,
                debit=Decimal("0"),
                credit=ln.amount,
            )
            n += 1

        VoucherLine.objects.create(
            voucher=voucher,
            line_no=n,
            account=debit_note.receivable_account,
            party=debit_note.customer_party,
            job=debit_note.job,
            currency=debit_note.currency,
            exchange_rate=debit_note.exchange_rate,
            debit=total_orig,
            credit=Decimal("0"),
        )

        post_voucher(voucher=voucher, user=user)

        for ln in lines:
            ab = _quantize_base(ln.amount, debit_note.exchange_rate)
            DebitNoteLine.objects.filter(pk=ln.pk).update(amount_base=ab)

        debit_note.posted_voucher = voucher
        debit_note.status = OperationalDocStatus.POSTED
        debit_note.updated_by = user
        debit_note.save(update_fields=["posted_voucher_id", "status", "updated_by", "updated_at"])

        _audit(
            tenant_id=debit_note.tenant_id,
            user=user,
            action=AccountingAuditAction.DEBIT_NOTE_POSTED,
            object_type="debit_note",
            object_id=debit_note.pk,
            payload={"note_no": debit_note.note_no, "voucher_no": voucher.voucher_no},
        )

    return debit_note


def post_credit_note(*, credit_note: CreditNote, user: AbstractUser | None) -> CreditNote:
    if credit_note.status != OperationalDocStatus.DRAFT:
        raise ValidationError({"status": "Only draft credit notes can be posted."})

    cfg = assert_voucher_date_allowed(tenant_id=credit_note.tenant_id, voucher_date=credit_note.document_date)
    base_id = cfg.base_currency_id
    _validate_fx(currency_id=credit_note.currency_id, base_currency_id=base_id, rate=credit_note.exchange_rate)

    _reject_bad_account("receivable_account", credit_note.receivable_account)

    lines = list(credit_note.lines.select_related("revenue_account").order_by("line_no"))
    if not lines:
        raise ValidationError({"lines": "At least one line is required."})

    for ln in lines:
        _reject_bad_account("revenue_account", ln.revenue_account)

    total_orig = sum((ln.amount for ln in lines), Decimal("0"))

    with transaction.atomic():
        credit_note = CreditNote.objects.select_for_update().get(pk=credit_note.pk)
        if credit_note.status != OperationalDocStatus.DRAFT:
            raise ValidationError({"status": "Credit note is no longer draft."})

        voucher = Voucher.objects.create(
            tenant_id=credit_note.tenant_id,
            branch=credit_note.branch,
            voucher_type=VoucherType.JV,
            voucher_no=generate_voucher_no(
                tenant=credit_note.tenant,
                voucher_type=VoucherType.JV,
                ref_date=credit_note.document_date,
            ),
            voucher_date=credit_note.document_date,
            reference_no=credit_note.note_no,
            narration=(credit_note.narration or f"Credit note {credit_note.note_no}")[:1024],
            status=VoucherStatus.DRAFT,
        )

        n = 1
        for ln in lines:
            VoucherLine.objects.create(
                voucher=voucher,
                line_no=n,
                account=ln.revenue_account,
                party=credit_note.customer_party,
                job=credit_note.job,
                currency=credit_note.currency,
                exchange_rate=credit_note.exchange_rate,
                debit=ln.amount,
                credit=Decimal("0"),
            )
            n += 1

        VoucherLine.objects.create(
            voucher=voucher,
            line_no=n,
            account=credit_note.receivable_account,
            party=credit_note.customer_party,
            job=credit_note.job,
            currency=credit_note.currency,
            exchange_rate=credit_note.exchange_rate,
            debit=Decimal("0"),
            credit=total_orig,
        )

        post_voucher(voucher=voucher, user=user)

        for ln in lines:
            ab = _quantize_base(ln.amount, credit_note.exchange_rate)
            CreditNoteLine.objects.filter(pk=ln.pk).update(amount_base=ab)

        credit_note.posted_voucher = voucher
        credit_note.status = OperationalDocStatus.POSTED
        credit_note.updated_by = user
        credit_note.save(update_fields=["posted_voucher_id", "status", "updated_by", "updated_at"])

        _audit(
            tenant_id=credit_note.tenant_id,
            user=user,
            action=AccountingAuditAction.CREDIT_NOTE_POSTED,
            object_type="credit_note",
            object_id=credit_note.pk,
            payload={"note_no": credit_note.note_no, "voucher_no": voucher.voucher_no},
        )

    return credit_note


def cancel_expense(*, expense: Expense, user: AbstractUser | None) -> Expense:
    if expense.status == OperationalDocStatus.CANCELLED:
        raise ValidationError({"status": "Expense is already cancelled."})

    if expense.status == OperationalDocStatus.DRAFT:
        expense.status = OperationalDocStatus.CANCELLED
        expense.updated_by = user
        expense.save(update_fields=["status", "updated_by", "updated_at"])
        _audit(
            tenant_id=expense.tenant_id,
            user=user,
            action=AccountingAuditAction.EXPENSE_CANCELLED,
            object_type="expense",
            object_id=expense.pk,
            payload={"expense_no": expense.expense_no, "phase": "draft"},
        )
        return expense

    if expense.status == OperationalDocStatus.POSTED:
        if not expense.posted_voucher_id:
            raise ValidationError({"posted_voucher": "Missing posted voucher reference."})
        reverse_voucher(
            voucher=expense.posted_voucher,
            user=user,
            narration=f"Cancel expense {expense.expense_no}",
        )
        expense.status = OperationalDocStatus.CANCELLED
        expense.updated_by = user
        expense.save(update_fields=["status", "updated_by", "updated_at"])
        _audit(
            tenant_id=expense.tenant_id,
            user=user,
            action=AccountingAuditAction.EXPENSE_CANCELLED,
            object_type="expense",
            object_id=expense.pk,
            payload={"expense_no": expense.expense_no, "phase": "posted_reversal"},
        )
        return expense

    raise ValidationError({"status": "Unsupported expense status for cancellation."})


def cancel_invoice(*, invoice: Invoice, user: AbstractUser | None) -> Invoice:
    if invoice.status == OperationalDocStatus.CANCELLED:
        raise ValidationError({"status": "Invoice is already cancelled."})

    if invoice.status == OperationalDocStatus.DRAFT:
        invoice.status = OperationalDocStatus.CANCELLED
        invoice.updated_by = user
        invoice.save(update_fields=["status", "updated_by", "updated_at"])
        _audit(
            tenant_id=invoice.tenant_id,
            user=user,
            action=AccountingAuditAction.INVOICE_CANCELLED,
            object_type="invoice",
            object_id=invoice.pk,
            payload={"invoice_no": invoice.invoice_no, "phase": "draft"},
        )
        return invoice

    if invoice.status == OperationalDocStatus.POSTED:
        if not invoice.posted_voucher_id:
            raise ValidationError({"posted_voucher": "Missing posted voucher reference."})
        reverse_voucher(
            voucher=invoice.posted_voucher,
            user=user,
            narration=f"Cancel invoice {invoice.invoice_no}",
        )
        invoice.status = OperationalDocStatus.CANCELLED
        invoice.updated_by = user
        invoice.save(update_fields=["status", "updated_by", "updated_at"])
        _audit(
            tenant_id=invoice.tenant_id,
            user=user,
            action=AccountingAuditAction.INVOICE_CANCELLED,
            object_type="invoice",
            object_id=invoice.pk,
            payload={"invoice_no": invoice.invoice_no, "phase": "posted_reversal"},
        )
        return invoice

    raise ValidationError({"status": "Unsupported invoice status for cancellation."})


def cancel_debit_note(*, debit_note: DebitNote, user: AbstractUser | None) -> DebitNote:
    if debit_note.status == OperationalDocStatus.CANCELLED:
        raise ValidationError({"status": "Debit note is already cancelled."})

    if debit_note.status == OperationalDocStatus.DRAFT:
        debit_note.status = OperationalDocStatus.CANCELLED
        debit_note.updated_by = user
        debit_note.save(update_fields=["status", "updated_by", "updated_at"])
        _audit(
            tenant_id=debit_note.tenant_id,
            user=user,
            action=AccountingAuditAction.DEBIT_NOTE_CANCELLED,
            object_type="debit_note",
            object_id=debit_note.pk,
            payload={"note_no": debit_note.note_no, "phase": "draft"},
        )
        return debit_note

    if debit_note.status == OperationalDocStatus.POSTED:
        if not debit_note.posted_voucher_id:
            raise ValidationError({"posted_voucher": "Missing posted voucher reference."})
        reverse_voucher(
            voucher=debit_note.posted_voucher,
            user=user,
            narration=f"Cancel debit note {debit_note.note_no}",
        )
        debit_note.status = OperationalDocStatus.CANCELLED
        debit_note.updated_by = user
        debit_note.save(update_fields=["status", "updated_by", "updated_at"])
        _audit(
            tenant_id=debit_note.tenant_id,
            user=user,
            action=AccountingAuditAction.DEBIT_NOTE_CANCELLED,
            object_type="debit_note",
            object_id=debit_note.pk,
            payload={"note_no": debit_note.note_no, "phase": "posted_reversal"},
        )
        return debit_note

    raise ValidationError({"status": "Unsupported debit note status for cancellation."})


def cancel_credit_note(*, credit_note: CreditNote, user: AbstractUser | None) -> CreditNote:
    if credit_note.status == OperationalDocStatus.CANCELLED:
        raise ValidationError({"status": "Credit note is already cancelled."})

    if credit_note.status == OperationalDocStatus.DRAFT:
        credit_note.status = OperationalDocStatus.CANCELLED
        credit_note.updated_by = user
        credit_note.save(update_fields=["status", "updated_by", "updated_at"])
        _audit(
            tenant_id=credit_note.tenant_id,
            user=user,
            action=AccountingAuditAction.CREDIT_NOTE_CANCELLED,
            object_type="credit_note",
            object_id=credit_note.pk,
            payload={"note_no": credit_note.note_no, "phase": "draft"},
        )
        return credit_note

    if credit_note.status == OperationalDocStatus.POSTED:
        if not credit_note.posted_voucher_id:
            raise ValidationError({"posted_voucher": "Missing posted voucher reference."})
        reverse_voucher(
            voucher=credit_note.posted_voucher,
            user=user,
            narration=f"Cancel credit note {credit_note.note_no}",
        )
        credit_note.status = OperationalDocStatus.CANCELLED
        credit_note.updated_by = user
        credit_note.save(update_fields=["status", "updated_by", "updated_at"])
        _audit(
            tenant_id=credit_note.tenant_id,
            user=user,
            action=AccountingAuditAction.CREDIT_NOTE_CANCELLED,
            object_type="credit_note",
            object_id=credit_note.pk,
            payload={"note_no": credit_note.note_no, "phase": "posted_reversal"},
        )
        return credit_note

    raise ValidationError({"status": "Unsupported credit note status for cancellation."})
