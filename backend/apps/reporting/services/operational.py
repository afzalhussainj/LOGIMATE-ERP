"""Operational aggregates across freight modules."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from django.db.models import Count, Sum
from django.db.models.functions import Coalesce

from apps.air_import.models import AirImportHAWB, AirImportMAWB
from apps.foundation.models import Job
from apps.opfinance.models import Invoice, OperationalDocStatus
from apps.sea_import.models import SeaImportContainer
from apps.sea_export.models import SeaExportContainer
from apps.trucking.models import TruckingTrip
from apps.warehouse.models import WarehouseMovement, WarehouseStockBalance


def job_status_report(
    *,
    tenant_id: int,
    date_from: date | None = None,
    date_to: date | None = None,
    branch_id: int | None = None,
    module_type: str | None = None,
    customer_id: int | None = None,
) -> dict[str, Any]:
    qs = Job.objects.filter(tenant_id=tenant_id)
    if branch_id:
        qs = qs.filter(branch_id=branch_id)
    if module_type:
        qs = qs.filter(module_type=module_type)
    if customer_id:
        qs = qs.filter(primary_customer_id=customer_id)
    if date_from:
        qs = qs.filter(created_at__date__gte=date_from)
    if date_to:
        qs = qs.filter(created_at__date__lte=date_to)

    by_status = dict(qs.values("status").annotate(c=Count("id")).values_list("status", "c"))
    return {
        "total_jobs": qs.count(),
        "by_status": by_status,
        "filters": {"module_type": module_type, "branch_id": branch_id},
    }


def invoice_history_summary(
    *,
    tenant_id: int,
    date_from: date | None = None,
    date_to: date | None = None,
    branch_id: int | None = None,
    job_id: int | None = None,
    customer_id: int | None = None,
    module_type: str | None = None,
) -> dict[str, Any]:
    qs = Invoice.objects.filter(tenant_id=tenant_id)
    if date_from:
        qs = qs.filter(document_date__gte=date_from)
    if date_to:
        qs = qs.filter(document_date__lte=date_to)
    if branch_id:
        qs = qs.filter(branch_id=branch_id)
    if job_id:
        qs = qs.filter(job_id=job_id)
    if customer_id:
        qs = qs.filter(customer_party_id=customer_id)
    if module_type:
        qs = qs.filter(module_type=module_type)

    by_status = dict(qs.values("status").annotate(c=Count("id")).values_list("status", "c"))
    rows = []
    for inv in qs.order_by("-document_date", "-id")[:500]:
        rows.append(
            {
                "id": inv.id,
                "invoice_no": inv.invoice_no,
                "document_date": inv.document_date.isoformat(),
                "status": inv.status,
                "job_id": inv.job_id,
                "customer_party_id": inv.customer_party_id,
                "module_type": inv.module_type,
            }
        )
    return {"count": qs.count(), "by_status": by_status, "recent": rows}


def shipment_status_summary(
    *,
    tenant_id: int,
    module: str | None = None,
) -> dict[str, Any]:
    """Roll-up HAWB/HBL-style status counts where models expose status."""
    out: dict[str, Any] = {}
    if module in (None, "air_import"):
        hawb = dict(
            AirImportHAWB.objects.filter(tenant_id=tenant_id)
            .values("status")
            .annotate(c=Count("id"))
            .values_list("status", "c")
        )
        mawb_count = AirImportMAWB.objects.filter(tenant_id=tenant_id).count()
        out["air_import"] = {"hawb_by_status": hawb, "mawb_count": mawb_count}
    return out


def container_summary(
    *,
    tenant_id: int,
    date_from: date | None = None,
    date_to: date | None = None,
) -> dict[str, Any]:
    si = SeaImportContainer.objects.filter(tenant_id=tenant_id)
    se = SeaExportContainer.objects.filter(tenant_id=tenant_id)
    if date_from:
        si = si.filter(created_at__date__gte=date_from)
        se = se.filter(created_at__date__gte=date_from)
    if date_to:
        si = si.filter(created_at__date__lte=date_to)
        se = se.filter(created_at__date__lte=date_to)
    si_by = dict(si.values("status").annotate(c=Count("id")).values_list("status", "c"))
    se_by = dict(se.values("status").annotate(c=Count("id")).values_list("status", "c"))
    return {
        "sea_import_containers": si.count(),
        "sea_export_containers": se.count(),
        "sea_import_by_status": si_by,
        "sea_export_by_status": se_by,
    }


def trucking_summary(
    *,
    tenant_id: int,
    date_from: date | None = None,
    date_to: date | None = None,
    driver_id: int | None = None,
) -> dict[str, Any]:
    qs = TruckingTrip.objects.filter(tenant_id=tenant_id)
    if date_from:
        qs = qs.filter(planned_dispatch_at__date__gte=date_from)
    if date_to:
        qs = qs.filter(planned_dispatch_at__date__lte=date_to)
    if driver_id:
        qs = qs.filter(driver_id=driver_id)
    by_status = dict(qs.values("status").annotate(c=Count("id")).values_list("status", "c"))
    return {"total_trips": qs.count(), "by_status": by_status}


def warehouse_summary(
    *,
    tenant_id: int,
) -> dict[str, Any]:
    stock_rows = WarehouseStockBalance.objects.filter(tenant_id=tenant_id).aggregate(
        n=Count("id"),
        qty=Coalesce(Sum("quantity_remaining"), Decimal("0")),
    )
    move_count = WarehouseMovement.objects.filter(tenant_id=tenant_id).count()
    return {
        "stock_balance_rows": stock_rows["n"] or 0,
        "quantity_remaining_total": str(stock_rows["qty"] or Decimal("0")),
        "movement_documents": move_count,
    }
