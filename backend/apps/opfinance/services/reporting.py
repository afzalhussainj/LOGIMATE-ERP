"""Job profitability from posted operational documents (base currency)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.db import connection
from django.db.models import DecimalField, Sum, Value
from django.db.models.functions import Coalesce

from apps.accounts.models import AccountingConfig
from apps.foundation.models import Job
from apps.opfinance.models import (
    CreditNoteLine,
    DebitNoteLine,
    ExpenseLine,
    InvoiceLine,
    OperationalDocStatus,
)


def profitability_aggregate(
    *,
    tenant_id: int,
    job_id: int | None = None,
    module_type: str | None = None,
    primary_customer_id: int | None = None,
    shipment_refs: dict[str, str] | None = None,
    air_export_hawb_id: int | None = None,
    sea_import_hbl_id: int | None = None,
    sea_export_hbl_id: int | None = None,
    clearance_job_sheet_id: int | None = None,
) -> dict[str, Any]:
    job_qs = Job.objects.filter(tenant_id=tenant_id)
    if job_id is not None:
        job_qs = job_qs.filter(pk=job_id)
    if module_type is not None:
        job_qs = job_qs.filter(module_type=module_type)
    if primary_customer_id is not None:
        job_qs = job_qs.filter(primary_customer_id=primary_customer_id)

    jids = list(job_qs.values_list("pk", flat=True))

    cfg = AccountingConfig.objects.filter(tenant_id=tenant_id).select_related("base_currency").first()
    base_currency_code = cfg.base_currency.code if cfg else None

    zero = Value(Decimal("0"))
    dec_out = DecimalField(max_digits=24, decimal_places=2)

    def sum_lines(qs):
        return qs.aggregate(t=Coalesce(Sum("amount_base"), zero, output_field=dec_out))["t"] or Decimal("0")

    if not jids:
        z = Decimal("0")
        return {
            "base_currency_code": base_currency_code,
            "job_ids": [],
            "total_revenue": "0.00",
            "total_expense": "0.00",
            "gross_profit": "0.00",
            "profit_margin_pct": None,
            "revenue": z,
            "cost": z,
            "profit": z,
            "margin_pct": None,
            "detail": "No jobs matched the profitability filters.",
        }

    inv_q = InvoiceLine.objects.filter(
        invoice__tenant_id=tenant_id,
        invoice__job_id__in=jids,
        invoice__status=OperationalDocStatus.POSTED,
    )
    dn_q = DebitNoteLine.objects.filter(
        debit_note__tenant_id=tenant_id,
        debit_note__job_id__in=jids,
        debit_note__status=OperationalDocStatus.POSTED,
    )
    cn_q = CreditNoteLine.objects.filter(
        credit_note__tenant_id=tenant_id,
        credit_note__job_id__in=jids,
        credit_note__status=OperationalDocStatus.POSTED,
    )
    ex_q = ExpenseLine.objects.filter(
        expense__tenant_id=tenant_id,
        expense__job_id__in=jids,
        expense__status=OperationalDocStatus.POSTED,
    )
    if shipment_refs:
        if connection.vendor == "sqlite":
            # SQLite JSONField __contains is not supported — narrow by FK columns when possible.
            hawb_no = shipment_refs.get("hawb")
            if hawb_no and len(jids) == 1:
                from apps.air_import.models import AirImportHAWB

                hid = (
                    AirImportHAWB.objects.filter(
                        tenant_id=tenant_id,
                        job_id=jids[0],
                        hawb_no=hawb_no,
                    )
                    .values_list("pk", flat=True)
                    .first()
                )
                if hid is not None:
                    inv_q = inv_q.filter(invoice__air_import_hawb_id=hid)
                    ex_q = ex_q.filter(expense__air_import_hawb_id=hid)
            # Other shipment_refs keys: JSON contains unsupported on SQLite — omit narrow filters.
        else:
            inv_q = inv_q.filter(invoice__shipment_refs__contains=shipment_refs)
            dn_q = dn_q.filter(debit_note__shipment_refs__contains=shipment_refs)
            cn_q = cn_q.filter(credit_note__shipment_refs__contains=shipment_refs)
            ex_q = ex_q.filter(expense__shipment_refs__contains=shipment_refs)

    if air_export_hawb_id is not None:
        inv_q = inv_q.filter(invoice__air_export_hawb_id=air_export_hawb_id)
        ex_q = ex_q.filter(expense__air_export_hawb_id=air_export_hawb_id)

    if sea_import_hbl_id is not None:
        inv_q = inv_q.filter(invoice__sea_import_hbl_id=sea_import_hbl_id)
        ex_q = ex_q.filter(expense__sea_import_hbl_id=sea_import_hbl_id)

    if sea_export_hbl_id is not None:
        inv_q = inv_q.filter(invoice__sea_export_hbl_id=sea_export_hbl_id)
        ex_q = ex_q.filter(expense__sea_export_hbl_id=sea_export_hbl_id)

    if clearance_job_sheet_id is not None:
        inv_q = inv_q.filter(invoice__clearance_job_sheet_id=clearance_job_sheet_id)
        ex_q = ex_q.filter(expense__clearance_job_sheet_id=clearance_job_sheet_id)

    inv_amt = sum_lines(inv_q)
    dn_amt = sum_lines(dn_q)
    cn_amt = sum_lines(cn_q)
    total_rev = inv_amt + dn_amt - cn_amt
    total_exp = sum_lines(ex_q)

    gross_profit = total_rev - total_exp
    margin_pct = None
    if total_rev != 0:
        margin_pct = float((gross_profit / total_rev * Decimal("100")).quantize(Decimal("0.01")))

    return {
        "base_currency_code": base_currency_code,
        "job_ids": jids,
        "total_revenue": str(total_rev.quantize(Decimal("0.01"))),
        "total_expense": str(total_exp.quantize(Decimal("0.01"))),
        "gross_profit": str(gross_profit.quantize(Decimal("0.01"))),
        "profit_margin_pct": margin_pct,
        # Legacy keys used by earlier placeholder consumers
        "revenue": total_rev.quantize(Decimal("0.01")),
        "cost": total_exp.quantize(Decimal("0.01")),
        "profit": gross_profit.quantize(Decimal("0.01")),
        "margin_pct": margin_pct,
        "detail": "Totals include posted invoices, customer debit/credit notes (base amounts), and posted expenses.",
    }


def calculate_job_profitability(job: Job) -> dict[str, Any]:
    """Single-job snapshot for GET .../jobs/{id}/profitability/."""
    return profitability_aggregate(tenant_id=job.tenant_id, job_id=job.pk)
