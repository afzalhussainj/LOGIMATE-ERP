"""Delivery order eligibility and printable payload."""

from __future__ import annotations

from typing import Any

from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.sea_import.models import SeaImportContainerStatus, SeaImportHBL, container_status_rank


def cargo_release_eligible(hbl: SeaImportHBL) -> bool:
    """Cargo may be released after arrival (tracked containers or manual ack)."""
    if hbl.arrival_acknowledged_at:
        return True
    qs = hbl.containers.all()
    if not qs.exists():
        return False
    min_rank = container_status_rank(SeaImportContainerStatus.ARRIVED)
    for c in qs:
        if container_status_rank(c.status) < min_rank:
            return False
    return True


def assert_can_create_delivery_order(hbl: SeaImportHBL) -> None:
    # Ensure latest arrival/container flags (caller may have patched HBL after serializer cached FK).
    hbl.refresh_from_db()
    if not cargo_release_eligible(hbl):
        raise ValidationError(
            "Delivery order requires arrival: acknowledge arrival on the HBL or move "
            "all containers to at least Arrived."
        )


def delivery_order_payload(*, hbl: SeaImportHBL, do_number: str, instructions: str) -> dict[str, Any]:
    mbl = hbl.mbl
    booking = mbl.booking
    return {
        "do_number": do_number,
        "issued_at": timezone.now().isoformat(),
        "hbl_no": hbl.hbl_no,
        "mbl_no": mbl.mbl_no,
        "booking_no": booking.booking_no,
        "job_no": booking.job.job_no,
        "consignee": getattr(hbl.consignee, "display_name", ""),
        "shipper": getattr(hbl.shipper, "display_name", ""),
        "pod": mbl.pod.name if mbl.pod_id else "",
        "pol": mbl.pol.name if mbl.pol_id else "",
        "vessel": mbl.vessel.name if mbl.vessel_id else "",
        "voyage_no": mbl.voyage_no,
        "release_instructions": instructions,
        "containers": [
            {
                "container_no": c.container_no,
                "size_ft": c.size_ft,
                "type": c.equipment_type,
                "seal_no": c.seal_no,
                "status": c.status,
            }
            for c in hbl.containers.all().order_by("container_no")
        ],
    }


def delivery_order_html(payload: dict[str, Any]) -> str:
    rows = "".join(
        f"<tr><td>{c['container_no']}</td><td>{c['size_ft']}</td><td>{c.get('type','')}</td>"
        f"<td>{c.get('seal_no','')}</td><td>{c.get('status','')}</td></tr>"
        for c in payload.get("containers") or []
    )
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Delivery Order {payload.get('do_number','')}</title>
<style>
body {{ font-family: system-ui, sans-serif; margin: 24px; color: #111; }}
h1 {{ font-size: 1.25rem; }}
table {{ border-collapse: collapse; width: 100%; margin-top: 16px; }}
th, td {{ border: 1px solid #ccc; padding: 8px; text-align: left; }}
th {{ background: #f3f4f6; }}
.meta td {{ border: none; padding: 4px 8px 4px 0; }}
</style></head><body>
<h1>Sea Import — Delivery Order</h1>
<table class="meta">
<tr><td><strong>DO No.</strong></td><td>{payload.get('do_number','')}</td></tr>
<tr><td><strong>Job</strong></td><td>{payload.get('job_no','')}</td></tr>
<tr><td><strong>Booking</strong></td><td>{payload.get('booking_no','')}</td></tr>
<tr><td><strong>MBL / HBL</strong></td><td>{payload.get('mbl_no','')} / {payload.get('hbl_no','')}</td></tr>
<tr><td><strong>Consignee</strong></td><td>{payload.get('consignee','')}</td></tr>
<tr><td><strong>Vessel / Voy</strong></td><td>{payload.get('vessel','')} {payload.get('voyage_no','')}</td></tr>
<tr><td><strong>POL / POD</strong></td><td>{payload.get('pol','')} → {payload.get('pod','')}</td></tr>
</table>
<p><strong>Release instructions</strong><br>{payload.get('release_instructions') or '—'}</p>
<table><thead><tr><th>Container</th><th>Size</th><th>Type</th><th>Seal</th><th>Status</th></tr></thead>
<tbody>{rows or '<tr><td colspan="5">No containers</td></tr>'}</tbody></table>
</body></html>"""
