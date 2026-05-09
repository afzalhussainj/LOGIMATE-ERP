"""Job profitability — placeholder until invoices/expenses are implemented."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from apps.foundation.models import Job


def calculate_job_profitability(job: Job) -> dict[str, Any]:
    """
    Return a profitability snapshot for API consumers.

    Future: join expense and invoice postings; return Decimal totals.
    """
    return {
        "job_id": job.id,
        "job_no": job.job_no,
        "currency": None,
        "revenue": Decimal("0"),
        "cost": Decimal("0"),
        "profit": Decimal("0"),
        "margin_pct": None,
        "detail": "Placeholder until billing and costing modules exist.",
    }
