"""On-demand HTML payloads for Sea Export documents."""

from __future__ import annotations

from typing import Any

from apps.sea_export.models import SeaExportBooking, SeaExportHBL, SeaExportMBL


def booking_confirmation_payload(booking: SeaExportBooking) -> dict[str, Any]:
    return {
        "booking_no": booking.booking_no,
        "booking_date": str(booking.booking_date),
        "customer": booking.customer.display_name,
        "shipper": booking.shipper.display_name,
        "pol": booking.pol.name,
        "pod": booking.pod.name,
        "final_destination": booking.final_destination,
        "freight_type": booking.freight_type,
        "service_type": booking.service_type,
        "incoterms": booking.incoterms,
        "status": booking.status,
    }


def booking_confirmation_html(payload: dict[str, Any]) -> str:
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Booking {payload.get('booking_no','')}</title>
<style>body{{font-family:system-ui;margin:24px}}table{{border-collapse:collapse;width:100%}}td{{padding:6px;border-bottom:1px solid #eee}}</style></head><body>
<h1>Sea Export — Booking confirmation</h1>
<table>
<tr><td><strong>Booking</strong></td><td>{payload.get('booking_no')}</td></tr>
<tr><td>Date</td><td>{payload.get('booking_date')}</td></tr>
<tr><td>Customer</td><td>{payload.get('customer')}</td></tr>
<tr><td>Shipper</td><td>{payload.get('shipper')}</td></tr>
<tr><td>POL / POD</td><td>{payload.get('pol')} → {payload.get('pod')}</td></tr>
<tr><td>Final destination</td><td>{payload.get('final_destination') or '—'}</td></tr>
<tr><td>Freight / Service</td><td>{payload.get('freight_type')} / {payload.get('service_type')}</td></tr>
<tr><td>Incoterms</td><td>{payload.get('incoterms')}</td></tr>
<tr><td>Status</td><td>{payload.get('status')}</td></tr>
</table>
</body></html>"""


def bl_print_payload(mbl: SeaExportMBL) -> dict[str, Any]:
    return {
        "mbl_no": mbl.mbl_no,
        "voyage_no": mbl.voyage_no,
        "vessel": mbl.vessel.name if mbl.vessel_id else "",
        "etd": str(mbl.etd) if mbl.etd else "",
        "eta": str(mbl.eta) if mbl.eta else "",
        "shipping_line": mbl.shipping_line.display_name if mbl.shipping_line_id else "",
        "hbls": [
            {
                "hbl_no": h.hbl_no,
                "shipper": h.shipper.display_name,
                "consignee": h.consignee.display_name,
                "cbm": str(h.cbm),
            }
            for h in mbl.hbls.all().order_by("hbl_no")
        ],
    }


def bl_print_html(payload: dict[str, Any]) -> str:
    rows = "".join(
        f"<tr><td>{x['hbl_no']}</td><td>{x['shipper']}</td><td>{x['consignee']}</td><td>{x['cbm']}</td></tr>"
        for x in payload.get("hbls") or []
    )
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>MBL {payload.get('mbl_no','')}</title>
<style>body{{font-family:system-ui;margin:24px}}table{{border-collapse:collapse;width:100%}}th,td{{border:1px solid #ccc;padding:8px}}</style></head><body>
<h1>Sea Export — Bill of lading (draft)</h1>
<p><strong>MBL</strong> {payload.get('mbl_no')} · Vessel {payload.get('vessel')} Voyage {payload.get('voyage_no')}</p>
<p>ETD {payload.get('etd') or '—'} ETA {payload.get('eta') or '—'} · Carrier {payload.get('shipping_line')}</p>
<table><thead><tr><th>HBL</th><th>Shipper</th><th>Consignee</th><th>CBM</th></tr></thead>
<tbody>{rows or '<tr><td colspan="4">No HBLs</td></tr>'}</tbody></table>
</body></html>"""


def manifest_payload(mbl: SeaExportMBL) -> dict[str, Any]:
    lines = []
    for h in mbl.hbls.prefetch_related("containers").all():
        for c in h.containers.all():
            lines.append(
                {
                    "container_no": c.container_no,
                    "size_ft": c.size_ft,
                    "seal": c.seal_no,
                    "hbl_no": h.hbl_no,
                    "gross_kg": str(c.gross_weight_kg) if c.gross_weight_kg is not None else "",
                }
            )
    return {"mbl_no": mbl.mbl_no, "lines": lines}


def manifest_html(payload: dict[str, Any]) -> str:
    rows = "".join(
        f"<tr><td>{x['container_no']}</td><td>{x['size_ft']}</td><td>{x['seal']}</td>"
        f"<td>{x['hbl_no']}</td><td>{x['gross_kg']}</td></tr>"
        for x in payload.get("lines") or []
    )
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Manifest {payload.get('mbl_no','')}</title>
<style>body{{font-family:system-ui;margin:24px}}table{{border-collapse:collapse;width:100%}}th,td{{border:1px solid #ccc;padding:8px}}</style></head><body>
<h1>Cargo manifest</h1>
<p>MBL {payload.get('mbl_no')}</p>
<table><thead><tr><th>Container</th><th>Ft</th><th>Seal</th><th>HBL</th><th>Gross kg</th></tr></thead>
<tbody>{rows or '<tr><td colspan="5">No containers</td></tr>'}</tbody></table>
</body></html>"""


def shipment_details_payload(hbl: SeaExportHBL) -> dict[str, Any]:
    mbl = hbl.mbl
    return {
        "hbl_no": hbl.hbl_no,
        "mbl_no": mbl.mbl_no,
        "shipper": hbl.shipper.display_name,
        "consignee": hbl.consignee.display_name,
        "cargo": hbl.cargo_description,
        "cbm": str(hbl.cbm),
        "packages": hbl.packages,
        "containers": list(hbl.containers.values_list("container_no", flat=True)),
    }


def shipment_details_html(payload: dict[str, Any]) -> str:
    ctr = ", ".join(payload.get("containers") or []) or "—"
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>HBL {payload.get('hbl_no','')}</title>
<style>body{{font-family:system-ui;margin:24px}}</style></head><body>
<h1>Shipment details</h1>
<p>HBL {payload.get('hbl_no')} under MBL {payload.get('mbl_no')}</p>
<p>Shipper: {payload.get('shipper')}<br/>Consignee: {payload.get('consignee')}</p>
<p>Cargo: {payload.get('cargo') or '—'}</p>
<p>CBM {payload.get('cbm')} · Packages {payload.get('packages') or '—'}</p>
<p>Containers: {ctr}</p>
</body></html>"""
