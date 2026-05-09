"""Print payloads — informational records only."""

from __future__ import annotations

from apps.custom_clearance.models import ClearanceJobSheet, GoodsDeclaration


def job_sheet_payload(sheet: ClearanceJobSheet) -> dict:
    job = sheet.job
    return {
        "title": "Clearance Job Sheet (record)",
        "job_no": job.job_no,
        "job_date": str(sheet.job_date),
        "customer": job.primary_customer.display_name,
        "vessel_place": sheet.vessel_place,
        "shipper_reference": sheet.shipper_reference,
        "house_reference": sheet.house_reference,
        "packages": sheet.packages,
        "weight_kg": str(sheet.weight_kg) if sheet.weight_kg is not None else None,
        "shipment_handled_by": sheet.shipment_handled_by,
        "salesperson": sheet.salesperson.get_full_name() if sheet.salesperson_id else None,
        "notice": "This document reflects internally recorded clearance data. Logimate does not file customs declarations.",
    }


def job_sheet_html(payload: dict) -> str:
    rows = "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in payload.items() if k != "notice")
    notice = payload.get("notice", "")
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"/><title>Job Sheet</title></head><body>
<h1>{payload.get("title","")}</h1><table border="1" cellpadding="6">{rows}</table>
<p><em>{notice}</em></p></body></html>"""


def clearance_record_payload(gd: GoodsDeclaration) -> dict:
    return {
        "title": "Goods Declaration Record",
        "gd_no": gd.gd_no,
        "gd_date": str(gd.gd_date),
        "status": gd.status,
        "form_e": gd.form_e or "",
        "form_e_date": str(gd.form_e_date) if gd.form_e_date else "",
        "commodity": gd.commodity,
        "container_reference": gd.container_reference,
        "duty_amount": str(gd.duty_amount),
        "taxes_amount": str(gd.taxes_amount),
        "other_charges": str(gd.other_charges),
        "clearance_reference": gd.clearance_reference or "",
        "notice": "Reference entry only — no customs filing is performed by this system.",
    }


def clearance_record_html(payload: dict) -> str:
    rows = "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in payload.items() if k != "notice")
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"/><title>GD Record</title></head><body>
<h1>{payload.get("title","")}</h1><table border="1" cellpadding="6">{rows}</table>
<p><em>{payload.get("notice","")}</em></p></body></html>"""
