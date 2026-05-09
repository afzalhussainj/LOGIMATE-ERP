"""Printable HTML payloads for manifest, delivery order, amendment letter."""

from __future__ import annotations

import html
from typing import Any

from django.utils import timezone

from apps.air_import.models import (
    AirImportAmendment,
    AirImportDeliveryOrder,
    AirImportHAWB,
    AirImportMAWB,
)


def build_manifest_payload(mawb: AirImportMAWB) -> dict[str, Any]:
    hawbs = (
        mawb.hawbs.select_related("job", "consignee", "shipper")
        .order_by("hawb_no")
        .all()
    )
    rows = []
    for h in hawbs:
        rows.append(
            {
                "hawb_no": h.hawb_no,
                "job_no": h.job.job_no,
                "consignee": h.consignee.display_name,
                "shipper": h.shipper.display_name if h.shipper_id else "",
                "pieces": h.pieces,
                "weight": str(h.weight) if h.weight is not None else "",
                "status": h.status,
                "cargo_details": h.cargo_details or {},
            }
        )
    return {
        "mawb_no": mawb.mawb_no,
        "flight_no": mawb.flight_no,
        "arrival_date": str(mawb.arrival_date) if mawb.arrival_date else "",
        "origin": mawb.origin,
        "destination": mawb.destination,
        "total_weight": str(mawb.total_weight) if mawb.total_weight is not None else "",
        "total_pieces": mawb.total_pieces,
        "hawbs": rows,
        "generated_at": timezone.now().isoformat(),
    }


def manifest_html(payload: dict[str, Any]) -> str:
    esc = html.escape
    rows_html = ""
    for r in payload.get("hawbs") or []:
        rows_html += (
            f"<tr><td>{esc(str(r.get('hawb_no','')))}</td>"
            f"<td>{esc(str(r.get('job_no','')))}</td>"
            f"<td>{esc(str(r.get('consignee','')))}</td>"
            f"<td>{esc(str(r.get('pieces','')))}</td>"
            f"<td>{esc(str(r.get('weight','')))}</td>"
            f"<td>{esc(str(r.get('status','')))}</td></tr>"
        )
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"/><title>Cargo Manifest {esc(payload.get('mawb_no',''))}</title>
<style>
body {{ font-family: system-ui, sans-serif; margin: 24px; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ border: 1px solid #ccc; padding: 8px; text-align: left; }}
h1 {{ font-size: 1.25rem; }}
.meta {{ color: #444; font-size: 0.9rem; margin-bottom: 16px; }}
</style></head><body>
<h1>Cargo manifest — MAWB {esc(str(payload.get('mawb_no','')))}</h1>
<div class="meta">
Flight: {esc(str(payload.get('flight_no','')))} · Arrival: {esc(str(payload.get('arrival_date','')))}<br/>
Route: {esc(str(payload.get('origin','')))} → {esc(str(payload.get('destination','')))}<br/>
Declared totals — Pieces: {esc(str(payload.get('total_pieces','')))} · Weight: {esc(str(payload.get('total_weight','')))}<br/>
Generated: {esc(str(payload.get('generated_at','')))}
</div>
<table><thead><tr><th>HAWB</th><th>Job</th><th>Consignee</th><th>Pieces</th><th>Weight</th><th>Status</th></tr></thead>
<tbody>{rows_html}</tbody></table>
</body></html>"""


def delivery_order_payload(do: AirImportDeliveryOrder) -> dict[str, Any]:
    h = (
        AirImportHAWB.objects.select_related("mawb", "job", "consignee", "shipper")
        .filter(pk=do.hawb_id)
        .first()
    )
    if not h:
        return {"do_number": do.do_number, "error": "HAWB missing"}
    m = h.mawb
    return {
        "do_number": do.do_number,
        "status": do.status,
        "issued_at": do.issued_at.isoformat() if do.issued_at else "",
        "delivery_instructions": do.delivery_instructions,
        "mawb_no": m.mawb_no,
        "hawb_no": h.hawb_no,
        "job_no": h.job.job_no,
        "consignee": {
            "display_name": h.consignee.display_name,
            "address": " ".join(
                filter(
                    None,
                    [
                        h.consignee.address_line1,
                        h.consignee.city,
                        h.consignee.country,
                    ],
                )
            ),
        },
        "pieces": h.pieces,
        "weight": str(h.weight) if h.weight is not None else "",
        "generated_at": timezone.now().isoformat(),
    }


def delivery_order_html(payload: dict[str, Any]) -> str:
    esc = html.escape
    c = payload.get("consignee") or {}
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"/><title>Delivery Order {esc(str(payload.get('do_number','')))}</title>
<style>body {{ font-family: system-ui, sans-serif; margin: 24px; }} h1 {{ font-size: 1.2rem; }}</style>
</head><body>
<h1>Delivery Order {esc(str(payload.get('do_number','')))}</h1>
<p><strong>MAWB</strong> {esc(str(payload.get('mawb_no','')))} · <strong>HAWB</strong> {esc(str(payload.get('hawb_no','')))}<br/>
<strong>Job</strong> {esc(str(payload.get('job_no','')))}</p>
<p><strong>Consignee</strong><br/>{esc(str(c.get('display_name','')))}<br/>{esc(str(c.get('address','')))}</p>
<p><strong>Cargo</strong> — Pieces: {esc(str(payload.get('pieces','')))} · Weight: {esc(str(payload.get('weight','')))}</p>
<p>{esc(str(payload.get('delivery_instructions','')))}</p>
<p style="color:#666;font-size:0.85rem;">Generated {esc(str(payload.get('generated_at','')))}</p>
</body></html>"""


def amendment_payload(am: AirImportAmendment) -> dict[str, Any]:
    return {
        "amendment_no": am.amendment_no,
        "subject": am.subject,
        "body": am.body,
        "previous_snapshot": am.previous_snapshot,
        "mawb_id": am.mawb_id,
        "hawb_id": am.hawb_id,
        "created_at": am.created_at.isoformat() if am.created_at else "",
    }


def amendment_html(am: AirImportAmendment) -> str:
    esc = html.escape
    payload = amendment_payload(am)
    snap = payload.get("previous_snapshot") or {}
    snap_pre = esc(str(snap)) if snap else ""
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"/><title>Amendment {esc(am.amendment_no)}</title>
<style>body {{ font-family: system-ui, sans-serif; margin: 24px; }} pre {{ background:#f5f5f5; padding:12px; }}</style>
</head><body>
<h1>Amendment Letter — {esc(am.amendment_no)}</h1>
<p><strong>{esc(am.subject)}</strong></p>
<div>{esc(am.body).replace(chr(10), '<br/>')}</div>
<h2>Prior snapshot</h2>
<pre>{snap_pre}</pre>
<p style="color:#666;font-size:0.85rem;">{esc(payload.get('created_at',''))}</p>
</body></html>"""

