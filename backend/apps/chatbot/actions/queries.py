"""Read-only query action handlers (no confirmation required)."""

from __future__ import annotations

import logging

from apps.chatbot.actions.base import BaseActionHandler, FieldSpec

logger = logging.getLogger(__name__)


class GetJobProfitabilityHandler(BaseActionHandler):
    """Return revenue, cost and gross margin for a single job."""

    required_field_specs = [
        FieldSpec("job_no", "Job Number", "e.g. J-2026-001"),
    ]

    def execute(self, resolved: dict) -> dict:
        from apps.foundation.models import Job
        from apps.opfinance.models import Expense, Invoice

        job_no = str(resolved.get("job_no", "")).strip()
        try:
            job = Job.objects.get(tenant=self.tenant, job_no__iexact=job_no)
        except Job.DoesNotExist:
            return {"reply": f"Job '{job_no}' not found."}

        total_revenue = sum(
            inv.lines.filter(invoice__status="posted").values_list(
                "unit_price", flat=True
            )
            for inv in Invoice.objects.filter(job=job)
        )
        # Simpler aggregate approach
        from django.db.models import Sum

        revenue = (
            Invoice.objects.filter(job=job, status="posted")
            .aggregate(total=Sum("lines__unit_price"))
            .get("total")
            or 0
        )
        cost = (
            Expense.objects.filter(job=job, status="posted")
            .aggregate(total=Sum("lines__unit_price"))
            .get("total")
            or 0
        )
        margin = float(revenue) - float(cost)
        margin_pct = (margin / float(revenue) * 100) if revenue else 0

        reply = (
            f"**Job Profitability: {job.job_no}**\n"
            f"- Module: {job.module_type}\n"
            f"- Status: {job.status}\n"
            f"- Revenue: {revenue:,.2f}\n"
            f"- Cost: {cost:,.2f}\n"
            f"- Gross Profit: {margin:,.2f}\n"
            f"- Margin: {margin_pct:.1f}%"
        )
        return {"reply": reply}

    def build_confirmation_summary(self, resolved: dict) -> str:
        return ""


class GetJobDetailsHandler(BaseActionHandler):
    """Return summary details for a single job."""

    required_field_specs = [
        FieldSpec("job_no", "Job Number", "e.g. J-2026-001"),
    ]

    def execute(self, resolved: dict) -> dict:
        from apps.foundation.models import Job

        job_no = str(resolved.get("job_no", "")).strip()
        try:
            job = Job.objects.select_related(
                "primary_customer", "shipper", "consignee", "branch"
            ).get(tenant=self.tenant, job_no__iexact=job_no)
        except Job.DoesNotExist:
            return {"reply": f"Job '{job_no}' not found."}

        lines = [
            f"**Job: {job.job_no}**",
            f"- Module: {job.module_type}",
            f"- Status: {job.status}",
            f"- Customer: {job.primary_customer.name if job.primary_customer else 'N/A'}",
        ]
        if job.origin:
            lines.append(f"- Origin: {job.origin}")
        if job.destination:
            lines.append(f"- Destination: {job.destination}")
        if job.opened_at:
            lines.append(f"- Opened: {job.opened_at.date()}")
        return {"reply": "\n".join(lines)}

    def build_confirmation_summary(self, resolved: dict) -> str:
        return ""


class ListAirImportHAWBsHandler(BaseActionHandler):
    """List air import HAWBs with optional filters."""

    required_field_specs = []

    def execute(self, resolved: dict) -> dict:
        from apps.air_import.models import AirImportHAWB, AirImportMAWB

        qs = AirImportHAWB.objects.filter(tenant=self.tenant).select_related(
            "mawb", "consignee", "job"
        )

        mawb_no = str(resolved.get("mawb_no", "")).strip()
        if mawb_no:
            try:
                mawb = AirImportMAWB.objects.get(
                    tenant=self.tenant, mawb_no__iexact=mawb_no
                )
                qs = qs.filter(mawb=mawb)
            except AirImportMAWB.DoesNotExist:
                return {"reply": f"MAWB '{mawb_no}' not found."}

        status = str(resolved.get("status", "")).strip().lower()
        if status:
            qs = qs.filter(status=status)

        qs = qs.order_by("-created_at")[:20]

        if not qs.exists():
            return {"reply": "No HAWBs found matching the criteria."}

        lines = ["**Air Import HAWBs** (up to 20 results)"]
        for hawb in qs:
            lines.append(
                f"- {hawb.hawb_no} | {hawb.consignee.name if hawb.consignee else 'N/A'} "
                f"| {hawb.status} | {hawb.job.job_no if hawb.job else 'N/A'}"
            )
        return {"reply": "\n".join(lines)}

    def build_confirmation_summary(self, resolved: dict) -> str:
        return ""


class ListJobsHandler(BaseActionHandler):
    """List operations jobs with optional filters."""

    required_field_specs = []

    def execute(self, resolved: dict) -> dict:
        from apps.foundation.models import Job

        qs = Job.objects.filter(tenant=self.tenant).select_related("primary_customer")

        module_type = str(resolved.get("module_type", "")).strip().lower()
        if module_type:
            qs = qs.filter(module_type=module_type)

        status = str(resolved.get("status", "")).strip().lower()
        if status:
            qs = qs.filter(status=status)

        qs = qs.order_by("-created_at")[:20]

        if not qs.exists():
            return {"reply": "No jobs found matching the criteria."}

        lines = ["**Jobs** (up to 20 results)"]
        for job in qs:
            customer = job.primary_customer.name if job.primary_customer else "N/A"
            lines.append(
                f"- {job.job_no} | {job.module_type} | {job.status} | {customer}"
            )
        return {"reply": "\n".join(lines)}

    def build_confirmation_summary(self, resolved: dict) -> str:
        return ""


class GetOutstandingStatementHandler(BaseActionHandler):
    """Return unpaid invoice totals for a customer party."""

    required_field_specs = [
        FieldSpec(
            "customer_name",
            "Customer Name",
            "Full or partial company name",
        )
    ]

    def execute(self, resolved: dict) -> dict:
        from django.db.models import Sum

        from apps.foundation.models import Party
        from apps.opfinance.models import Invoice

        customer_name = str(resolved.get("customer_name", "")).strip()
        parties = Party.objects.filter(
            tenant=self.tenant, name__icontains=customer_name
        )
        if not parties.exists():
            return {"reply": f"Customer '{customer_name}' not found."}

        # Use the first matching party
        party = parties.first()

        posted_invoices = Invoice.objects.filter(
            tenant=self.tenant,
            customer_party=party,
            status="posted",
        ).select_related("currency")

        if not posted_invoices.exists():
            return {
                "reply": f"No posted invoices found for **{party.name}**."
            }

        # Group by currency
        summary: dict[str, float] = {}
        for inv in posted_invoices:
            currency_code = (
                inv.currency.code if inv.currency else "BASE"
            )
            line_total = (
                inv.lines.aggregate(t=Sum("unit_price"))["t"] or 0
            )
            summary[currency_code] = summary.get(currency_code, 0) + float(
                line_total
            )

        lines = [f"**Outstanding Statement: {party.name}**"]
        for currency, total in summary.items():
            lines.append(f"- {currency}: {total:,.2f}")
        lines.append(
            f"\n_(Based on {posted_invoices.count()} posted invoice(s). "
            "Payment allocations are not deducted here.)_"
        )
        return {"reply": "\n".join(lines)}

    def build_confirmation_summary(self, resolved: dict) -> str:
        return ""
