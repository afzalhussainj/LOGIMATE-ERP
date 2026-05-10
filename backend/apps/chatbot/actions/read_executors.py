"""
Phase 19 read-only action executors.

Each executor:
  - Accepts (user, tenant) at construction
  - execute(payload: dict) -> {"reply": str, "data": dict}
  - Is registered in READ_EXECUTOR_REGISTRY at the bottom of this module
  - Never calls the LLM — all data comes from existing DB selectors/services
  - Never writes to the DB
"""

from __future__ import annotations

import logging
from datetime import date
from decimal import Decimal

logger = logging.getLogger(__name__)

# ── Shared helpers ────────────────────────────────────────────────────── #

_ZERO = Decimal("0")
_TWO_DP = Decimal("0.01")


def _parse_date(value: str | None) -> date | None:
    """Parse YYYY-MM-DD string → date; return None if blank or unparseable."""
    v = (value or "").strip()
    if not v:
        return None
    try:
        return date.fromisoformat(v)
    except ValueError:
        return None


def _str(value) -> str:
    return str(value or "")


# ── Base ──────────────────────────────────────────────────────────────── #

class BaseReadExecutor:
    def __init__(self, user, tenant) -> None:
        self.user = user
        self.tenant = tenant

    def execute(self, payload: dict) -> dict:
        raise NotImplementedError


# ── 1. get_job_summary ────────────────────────────────────────────────── #

class GetJobSummaryExecutor(BaseReadExecutor):
    def execute(self, payload: dict) -> dict:
        from apps.foundation.models import Job

        job_no = _str(payload.get("job_no")).strip()
        if not job_no:
            return {"reply": "Please provide a job number."}

        try:
            job = Job.objects.select_related(
                "primary_customer", "shipper", "consignee", "branch"
            ).get(tenant=self.tenant, job_no__iexact=job_no)
        except Job.DoesNotExist:
            return {"reply": f"Job '{job_no}' not found."}

        customer = job.primary_customer.display_name if job.primary_customer_id else "N/A"
        shipper = job.shipper.display_name if job.shipper_id else None
        consignee = job.consignee.display_name if job.consignee_id else None
        branch = job.branch.name if job.branch_id else None

        lines = [
            f"**Job: {job.job_no}**",
            f"- Module: {job.module_type.replace('_', ' ').title()}",
            f"- Status: {job.status.replace('_', ' ').title()}",
            f"- Customer: {customer}",
            f"- Direction: {job.direction.title()}",
        ]
        if job.origin:
            lines.append(f"- Origin: {job.origin}")
        if job.destination:
            lines.append(f"- Destination: {job.destination}")
        if shipper:
            lines.append(f"- Shipper: {shipper}")
        if consignee:
            lines.append(f"- Consignee: {consignee}")
        if branch:
            lines.append(f"- Branch: {branch}")
        if job.opened_at:
            lines.append(f"- Opened: {job.opened_at.date()}")

        data = {
            "type": "job_card",
            "job_no": job.job_no,
            "module_type": job.module_type,
            "status": job.status,
            "customer": customer,
            "direction": job.direction,
            "origin": job.origin or None,
            "destination": job.destination or None,
            "shipper": shipper,
            "consignee": consignee,
            "branch": branch,
            "opened_at": job.opened_at.date().isoformat() if job.opened_at else None,
        }
        return {"reply": "\n".join(lines), "data": data}


# ── 2. get_job_profitability ──────────────────────────────────────────── #

class GetJobProfitabilityExecutor(BaseReadExecutor):
    def execute(self, payload: dict) -> dict:
        from django.db.models import Sum
        from apps.foundation.models import Job
        from apps.opfinance.models import Expense, Invoice

        job_no = _str(payload.get("job_no")).strip()
        if not job_no:
            return {"reply": "Please provide a job number."}

        try:
            job = Job.objects.select_related("primary_customer").get(
                tenant=self.tenant, job_no__iexact=job_no
            )
        except Job.DoesNotExist:
            return {"reply": f"Job '{job_no}' not found."}

        revenue = Decimal(str(
            Invoice.objects.filter(tenant=self.tenant, job=job, status="posted")
            .aggregate(total=Sum("lines__amount_base"))["total"]
            or _ZERO
        ))
        cost = Decimal(str(
            Expense.objects.filter(tenant=self.tenant, job=job, status="posted")
            .aggregate(total=Sum("lines__amount_base"))["total"]
            or _ZERO
        ))
        gross_profit = revenue - cost
        margin_pct = float(gross_profit / revenue * 100) if revenue else 0.0
        customer = job.primary_customer.display_name if job.primary_customer_id else "N/A"

        lines = [
            f"**Job Profitability: {job.job_no}**",
            f"- Module: {job.module_type.replace('_', ' ').title()}",
            f"- Status: {job.status.replace('_', ' ').title()}",
            f"- Customer: {customer}",
            f"- Revenue: {revenue:,.2f}",
            f"- Cost: {cost:,.2f}",
            f"- Gross Profit: {gross_profit:,.2f}",
            f"- Margin: {margin_pct:.1f}%",
            "_(Amounts in base currency, posted documents only.)_",
        ]
        data = {
            "type": "profitability_summary",
            "job_no": job.job_no,
            "module_type": job.module_type,
            "status": job.status,
            "revenue": str(revenue.quantize(_TWO_DP)),
            "cost": str(cost.quantize(_TWO_DP)),
            "gross_profit": str(gross_profit.quantize(_TWO_DP)),
            "margin_pct": round(margin_pct, 2),
        }
        return {"reply": "\n".join(lines), "data": data}


# ── 3. generate_ledger_report ─────────────────────────────────────────── #

class GenerateLedgerReportExecutor(BaseReadExecutor):
    def execute(self, payload: dict) -> dict:
        from apps.accounts.models import Account
        from apps.accounts.services.selectors import ledger_report

        date_from = _parse_date(_str(payload.get("date_from")))
        date_to = _parse_date(_str(payload.get("date_to")))
        if not date_from or not date_to:
            return {"reply": "Please provide date_from and date_to (YYYY-MM-DD)."}

        account_code = _str(payload.get("account_code") or payload.get("account")).strip()
        account_id = None
        if account_code:
            acct = Account.objects.filter(tenant=self.tenant, code=account_code).first()
            if not acct:
                return {"reply": f"Account code '{account_code}' not found."}
            account_id = acct.id

        rows = ledger_report(
            tenant_id=self.tenant.id,
            date_from=date_from,
            date_to=date_to,
            account_id=account_id,
        )
        total = len(rows)

        if not rows:
            return {
                "reply": f"No ledger entries found for {date_from} to {date_to}.",
                "data": {"type": "table", "columns": [], "rows": [], "total": 0},
            }

        header = f"**Ledger Report: {date_from} to {date_to}** ({total} entr{'y' if total == 1 else 'ies'})"
        reply_lines = [header]
        for r in rows[:20]:
            reply_lines.append(
                f"- {r['entry_date']} | {r['voucher_no']} | {r['account_code']}"
                f" | Dr: {r['amount_base_debit']} | Cr: {r['amount_base_credit']}"
            )
        if total > 20:
            reply_lines.append(f"\n_Showing first 20 of {total} entries._")

        columns = ["Date", "Voucher No", "Account", "Party", "Job", "Debit (Base)", "Credit (Base)"]
        table_rows = [
            [
                r["entry_date"],
                r["voucher_no"],
                f"{r['account_code']} — {r['account_name']}",
                r.get("party_name") or "",
                r.get("job_no") or "",
                r["amount_base_debit"],
                r["amount_base_credit"],
            ]
            for r in rows[:200]
        ]
        data = {
            "type": "table",
            "columns": columns,
            "rows": table_rows,
            "total": total,
            "date_from": date_from.isoformat(),
            "date_to": date_to.isoformat(),
        }
        return {"reply": "\n".join(reply_lines), "data": data}


# ── 4. generate_job_status_report ─────────────────────────────────────── #

class GenerateJobStatusReportExecutor(BaseReadExecutor):
    def execute(self, payload: dict) -> dict:
        from apps.reporting.services.operational import job_status_report

        module_type = _str(payload.get("module_type")).strip().lower() or None
        status_filter = _str(payload.get("status")).strip().lower() or None
        date_from = _parse_date(_str(payload.get("date_from")))
        date_to = _parse_date(_str(payload.get("date_to")))

        result = job_status_report(
            tenant_id=self.tenant.id,
            date_from=date_from,
            date_to=date_to,
            module_type=module_type,
        )
        by_status = dict(result["by_status"])

        if status_filter:
            by_status = {k: v for k, v in by_status.items() if k == status_filter}

        total = sum(by_status.values()) if by_status else 0
        label = module_type.replace("_", " ").title() if module_type else "All Modules"
        header = f"**Job Status Report — {label}** ({total} job{'s' if total != 1 else ''})"

        reply_lines = [header]
        if by_status:
            for s, count in sorted(by_status.items()):
                reply_lines.append(f"- {s.replace('_', ' ').title()}: {count}")
        else:
            reply_lines.append("No jobs found for the selected criteria.")

        columns = ["Status", "Count"]
        table_rows = [[s.replace("_", " ").title(), count] for s, count in sorted(by_status.items())]
        data = {
            "type": "table",
            "columns": columns,
            "rows": table_rows,
            "total": total,
            "by_status": by_status,
            "module_type": module_type,
        }
        return {"reply": "\n".join(reply_lines), "data": data}


# ── 5. generate_invoice_history_report ───────────────────────────────── #

class GenerateInvoiceHistoryReportExecutor(BaseReadExecutor):
    def execute(self, payload: dict) -> dict:
        from apps.foundation.models import Party
        from apps.reporting.services.operational import invoice_history_summary

        party_name = _str(payload.get("party_name") or payload.get("customer_name")).strip()
        date_from = _parse_date(_str(payload.get("date_from")))
        date_to = _parse_date(_str(payload.get("date_to")))

        customer_id = None
        if party_name:
            party = Party.objects.filter(
                tenant=self.tenant, display_name__icontains=party_name
            ).first()
            if not party:
                return {"reply": f"Party '{party_name}' not found."}
            customer_id = party.id

        result = invoice_history_summary(
            tenant_id=self.tenant.id,
            date_from=date_from,
            date_to=date_to,
            customer_id=customer_id,
        )
        count = result["count"]
        by_status = result["by_status"]
        recent = result["recent"]

        subj = f" for {party_name}" if party_name else ""
        header = f"**Invoice History{subj}** ({count} invoice{'s' if count != 1 else ''})"
        reply_lines = [header]
        for s, cnt in sorted(by_status.items()):
            reply_lines.append(f"- {s.title()}: {cnt}")
        if recent:
            reply_lines.append("\n**Recent:**")
            for inv in recent[:10]:
                reply_lines.append(f"- {inv['invoice_no']} | {inv['document_date']} | {inv['status']}")
        if count > 20:
            reply_lines.append(f"\n_Showing first 20 of {count} entries._")

        columns = ["Invoice No", "Date", "Status", "Module"]
        table_rows = [
            [r["invoice_no"], r["document_date"], r["status"], r.get("module_type", "")]
            for r in recent[:200]
        ]
        data = {
            "type": "table",
            "columns": columns,
            "rows": table_rows,
            "total": count,
            "by_status": by_status,
        }
        return {"reply": "\n".join(reply_lines), "data": data}


# ── 6. generate_outstanding_statement ────────────────────────────────── #

class GenerateOutstandingStatementExecutor(BaseReadExecutor):
    def execute(self, payload: dict) -> dict:
        from django.db.models import DecimalField, Sum, Value
        from django.db.models.functions import Coalesce
        from apps.foundation.models import Party
        from apps.opfinance.models import Invoice

        party_name = _str(payload.get("party_name")).strip()
        if not party_name:
            return {"reply": "Please provide a party name."}

        parties = Party.objects.filter(tenant=self.tenant, display_name__icontains=party_name)
        if not parties.exists():
            return {"reply": f"Party '{party_name}' not found."}
        party = parties.first()

        # Aggregate by currency in a single query (avoid N+1)
        lines_agg = (
            Invoice.objects.filter(
                tenant=self.tenant, customer_party=party, status="posted"
            )
            .values("currency__code")
            .annotate(
                total=Coalesce(
                    Sum("lines__amount"),
                    Value(_ZERO),
                    output_field=DecimalField(max_digits=18, decimal_places=2),
                )
            )
            .order_by("currency__code")
        )

        count = Invoice.objects.filter(
            tenant=self.tenant, customer_party=party, status="posted"
        ).count()

        if not count:
            return {
                "reply": f"No posted invoices found for **{party.display_name}**.",
                "data": {
                    "type": "outstanding_statement",
                    "party_name": party.display_name,
                    "balances": [],
                    "invoice_count": 0,
                },
            }

        summary = {row["currency__code"]: Decimal(str(row["total"])) for row in lines_agg}

        reply_lines = [f"**Outstanding Statement: {party.display_name}**"]
        for currency_code, total in sorted(summary.items()):
            reply_lines.append(f"- {currency_code}: {total:,.2f}")
        reply_lines.append(f"\n_(Based on {count} posted invoice(s). Payment allocations are not deducted.)_")

        data = {
            "type": "outstanding_statement",
            "party_name": party.display_name,
            "balances": [
                {"currency": c, "amount": str(t.quantize(_TWO_DP))}
                for c, t in sorted(summary.items())
            ],
            "invoice_count": count,
        }
        return {"reply": "\n".join(reply_lines), "data": data}


# ── 7. generate_warehouse_stock_report ───────────────────────────────── #

class GenerateWarehouseStockReportExecutor(BaseReadExecutor):
    def execute(self, payload: dict) -> dict:
        from apps.warehouse.models import WarehouseStockBalance

        qs = WarehouseStockBalance.objects.filter(tenant=self.tenant).select_related(
            "job", "warehouse_item", "location"
        )

        job_no = _str(payload.get("job_no")).strip()
        if job_no:
            qs = qs.filter(job__job_no__iexact=job_no)

        item_desc = _str(payload.get("item_description")).strip()
        if item_desc:
            qs = qs.filter(warehouse_item__description__icontains=item_desc)

        location_code = _str(payload.get("location_code")).strip()
        if location_code:
            qs = qs.filter(location__location_code__icontains=location_code)

        qs = qs.order_by("job__job_no", "warehouse_item__sequence_no")
        total = qs.count()
        items = list(qs[:50])

        if not items:
            return {
                "reply": "No stock found for the selected criteria.",
                "data": {"type": "table", "columns": [], "rows": [], "total": 0},
            }

        reply_lines = [f"**Warehouse Stock Report** ({total} row{'s' if total != 1 else ''})"]
        for row in items[:10]:
            reply_lines.append(
                f"- {row.job.job_no} | {row.warehouse_item.description[:40]}"
                f" | {row.location.location_code} | Rem: {row.quantity_remaining}"
            )
        if total > 10:
            reply_lines.append(f"_Showing first 10 of {total} rows._")

        columns = ["Job", "Item", "SKU", "Location", "Qty Total", "Qty Available", "Qty Remaining"]
        table_rows = [
            [
                row.job.job_no,
                row.warehouse_item.description[:80],
                row.warehouse_item.sku or "",
                row.location.location_code,
                str(row.quantity_total),
                str(row.quantity_available),
                str(row.quantity_remaining),
            ]
            for row in items
        ]
        data = {"type": "table", "columns": columns, "rows": table_rows, "total": total}
        return {"reply": "\n".join(reply_lines), "data": data}


# ── 8. generate_trucking_trip_report ─────────────────────────────────── #

class GenerateTruckingTripReportExecutor(BaseReadExecutor):
    def execute(self, payload: dict) -> dict:
        from apps.trucking.models import TruckingTrip

        qs = TruckingTrip.objects.filter(tenant=self.tenant).select_related(
            "trucking_container__job", "customer_party", "vehicle", "driver"
        )

        job_no = _str(payload.get("job_no")).strip()
        if job_no:
            qs = qs.filter(trucking_container__job__job_no__iexact=job_no)

        container_no = _str(payload.get("container_no")).strip()
        if container_no:
            qs = qs.filter(trucking_container__container_no__icontains=container_no)

        driver_name = _str(payload.get("driver_name")).strip()
        if driver_name:
            qs = qs.filter(driver__full_name__icontains=driver_name)

        status_filter = _str(payload.get("status")).strip().lower()
        if status_filter:
            qs = qs.filter(status=status_filter)

        date_from = _parse_date(_str(payload.get("date_from")))
        date_to = _parse_date(_str(payload.get("date_to")))
        if date_from:
            qs = qs.filter(planned_dispatch_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(planned_dispatch_at__date__lte=date_to)

        qs = qs.order_by("-planned_dispatch_at")
        total = qs.count()
        trips = list(qs[:50])

        if not trips:
            return {
                "reply": "No trips found for the selected criteria.",
                "data": {"type": "table", "columns": [], "rows": [], "total": 0},
            }

        reply_lines = [f"**Trucking Trip Report** ({total} trip{'s' if total != 1 else ''})"]
        for trip in trips[:10]:
            dispatch = trip.planned_dispatch_at.date().isoformat() if trip.planned_dispatch_at else "N/A"
            reply_lines.append(
                f"- {trip.trip_no} | {trip.trucking_container.container_no}"
                f" | {trip.driver.full_name} | {trip.status} | {dispatch}"
            )
        if total > 10:
            reply_lines.append(f"_Showing first 10 of {total} trips._")

        columns = [
            "Trip No", "Container", "Customer", "Driver", "Vehicle",
            "Status", "Planned Dispatch", "Actual Delivery",
        ]
        table_rows = [
            [
                trip.trip_no,
                trip.trucking_container.container_no,
                trip.customer_party.display_name if trip.customer_party_id else "",
                trip.driver.full_name if trip.driver_id else "",
                trip.vehicle.truck_no if trip.vehicle_id else "",
                trip.status,
                trip.planned_dispatch_at.date().isoformat() if trip.planned_dispatch_at else "",
                trip.actual_delivery_at.date().isoformat() if trip.actual_delivery_at else "",
            ]
            for trip in trips
        ]
        data = {"type": "table", "columns": columns, "rows": table_rows, "total": total}
        return {"reply": "\n".join(reply_lines), "data": data}


# ── Registry ──────────────────────────────────────────────────────────── #

READ_EXECUTOR_REGISTRY: dict[str, type[BaseReadExecutor]] = {
    "get_job_summary": GetJobSummaryExecutor,
    "get_job_profitability": GetJobProfitabilityExecutor,
    "generate_ledger_report": GenerateLedgerReportExecutor,
    "generate_job_status_report": GenerateJobStatusReportExecutor,
    "generate_invoice_history_report": GenerateInvoiceHistoryReportExecutor,
    "generate_outstanding_statement": GenerateOutstandingStatementExecutor,
    "generate_warehouse_stock_report": GenerateWarehouseStockReportExecutor,
    "generate_trucking_trip_report": GenerateTruckingTripReportExecutor,
}
