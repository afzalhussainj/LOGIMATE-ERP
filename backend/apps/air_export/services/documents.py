"""Printable HTML payloads for Air Export documents."""

from __future__ import annotations

import html
from typing import Any

from django.utils import timezone

from apps.air_export.models import AirExportHAWB, AirExportMAWB


def build_manifest_payload(mawb: AirExportMAWB) -> dict[str, Any]:
    hawbs = mawb.hawbs.select_related("job", "consignee", "shipper").order_by("hawb_no").all()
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
        "departure_date": str(mawb.departure_date) if mawb.departure_date else "",
        "origin": mawb.origin,
        "destination": mawb.destination,
        "job_no": mawb.job.job_no,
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
<html><head><meta charset="utf-8"/><title>Export Manifest {esc(payload.get('mawb_no',''))}</title>
<style>
body {{ font-family: system-ui, sans-serif; margin: 24px; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ border: 1px solid #ccc; padding: 8px; text-align: left; }}
h1 {{ font-size: 1.25rem; }}
.meta {{ color: #444; font-size: 0.9rem; margin-bottom: 16px; }}
</style></head><body>
<h1>Air export cargo manifest — MAWB {esc(str(payload.get('mawb_no','')))}</h1>
<div class="meta">
Master job: {esc(str(payload.get('job_no','')))}<br/>
Flight: {esc(str(payload.get('flight_no','')))} · Departure: {esc(str(payload.get('departure_date','')))}<br/>
Route: {esc(str(payload.get('origin','')))} → {esc(str(payload.get('destination','')))}<br/>
Declared totals — Pieces: {esc(str(payload.get('total_pieces','')))} · Weight: {esc(str(payload.get('total_weight','')))}<br/>
Generated: {esc(str(payload.get('generated_at','')))}
</div>
<table><thead><tr><th>HAWB</th><th>Job</th><th>Consignee</th><th>Pieces</th><th>Weight</th><th>Status</th></tr></thead>
<tbody>{rows_html}</tbody></table>
</body></html>"""


def hawb_airway_bill_payload(hawb: AirExportHAWB) -> dict[str, Any]:
    m = hawb.mawb
    return {
        "document": "HAWB",
        "hawb_no": hawb.hawb_no,
        "mawb_no": m.mawb_no,
        "flight_no": m.flight_no,
        "departure_date": str(m.departure_date) if m.departure_date else "",
        "origin": m.origin,
        "destination": m.destination,
        "job_no": hawb.job.job_no,
        "shipper": hawb.shipper.display_name if hawb.shipper_id else "",
        "consignee": hawb.consignee.display_name,
        "notify_party": "",
        "pieces": hawb.pieces,
        "weight": str(hawb.weight) if hawb.weight is not None else "",
        "cargo_details": hawb.cargo_details or {},
        "generated_at": timezone.now().isoformat(),
    }


def mawb_airway_bill_payload(mawb: AirExportMAWB) -> dict[str, Any]:
    return {
        "document": "MAWB",
        "mawb_no": mawb.mawb_no,
        "flight_no": mawb.flight_no,
        "departure_date": str(mawb.departure_date) if mawb.departure_date else "",
        "origin": mawb.origin,
        "destination": mawb.destination,
        "job_no": mawb.job.job_no,
        "airline": mawb.airline.display_name if mawb.airline_id else "",
        "total_pieces": mawb.total_pieces,
        "total_weight": str(mawb.total_weight) if mawb.total_weight is not None else "",
        "hawb_count": mawb.hawbs.count(),
        "generated_at": timezone.now().isoformat(),
    }


def shipment_details_payload(mawb: AirExportMAWB) -> dict[str, Any]:
    base = build_manifest_payload(mawb)
    base["document"] = "shipment_details"
    base["notes"] = mawb.notes
    return base


def pre_alert_payload(mawb: AirExportMAWB) -> dict[str, Any]:
    manifest = build_manifest_payload(mawb)
    manifest["document"] = "pre_alert"
    manifest["alert_title"] = "Pre-alert statement"
    return manifest


def simple_document_html(title: str, payload: dict[str, Any]) -> str:
    esc = html.escape
    rows = "".join(f"<tr><td>{esc(str(k))}</td><td>{esc(str(v))}</td></tr>" for k, v in payload.items() if k != "hawbs")
    hawb_block = ""
    if isinstance(payload.get("hawbs"), list):
        hawb_block = "<h2>Houses</h2><table><thead><tr><th>HAWB</th><th>Job</th><th>Consignee</th><th>Pieces</th><th>Weight</th></tr></thead><tbody>"
        for r in payload["hawbs"]:
            hawb_block += (
                f"<tr><td>{esc(str(r.get('hawb_no','')))}</td>"
                f"<td>{esc(str(r.get('job_no','')))}</td>"
                f"<td>{esc(str(r.get('consignee','')))}</td>"
                f"<td>{esc(str(r.get('pieces','')))}</td>"
                f"<td>{esc(str(r.get('weight','')))}</td></tr>"
            )
        hawb_block += "</tbody></table>"
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"/><title>{esc(title)}</title>
<style>body{{font-family:system-ui,sans-serif;margin:24px}}table{{border-collapse:collapse;width:100%}}
th,td{{border:1px solid #ccc;padding:8px;text-align:left}}</style></head><body>
<h1>{esc(title)}</h1>
<table><tbody>{rows}</tbody></table>
{hawb_block}
</body></html>"""


def log_document(*, tenant, kind: str, user, mawb=None, hawb=None, title: str = ""):
    from apps.air_export.models import AirExportDocumentLog

    return AirExportDocumentLog.objects.create(
        tenant=tenant,
        kind=kind,
        mawb=mawb,
        hawb=hawb,
        title=title[:255],
        created_by=user,
    )
