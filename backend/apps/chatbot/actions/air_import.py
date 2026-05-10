"""Action handlers for Air Import operations."""

from __future__ import annotations

import logging

from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.chatbot.actions.base import BaseActionHandler, FieldSpec

logger = logging.getLogger(__name__)


class _MockRequest:
    """Minimal request stand-in for serializer context (requires user.tenant only)."""

    def __init__(self, user) -> None:
        self.user = user


class CreateAirImportHAWBHandler(BaseActionHandler):
    """Create a new HAWB under an existing MAWB."""

    required_field_specs = [
        FieldSpec("mawb_no", "MAWB Number", "e.g. MH-2024-001"),
        FieldSpec("consignee_name", "Consignee Name", "Full or partial company name"),
        FieldSpec("weight", "Weight (KG)", "e.g. 100.5"),
        FieldSpec("pieces", "Number of Pieces", "e.g. 5"),
    ]

    def resolve_fields(self, extracted: dict) -> dict:
        from apps.air_import.models import AirImportMAWB
        from apps.foundation.models import Party

        resolved: dict = {}

        # -- MAWB --------------------------------------------------------
        mawb_no = str(extracted.get("mawb_no", "")).strip()
        try:
            mawb = AirImportMAWB.objects.get(
                tenant=self.tenant, mawb_no__iexact=mawb_no
            )
        except AirImportMAWB.DoesNotExist:
            raise ValueError(f"MAWB '{mawb_no}' not found.")
        resolved["mawb"] = mawb.id
        resolved["_mawb_no"] = mawb.mawb_no

        # -- Consignee ---------------------------------------------------
        consignee_name = str(extracted.get("consignee_name", "")).strip()
        parties = Party.objects.filter(
            tenant=self.tenant, name__icontains=consignee_name
        )
        if not parties.exists():
            raise ValueError(f"Party '{consignee_name}' not found.")
        if parties.count() > 1:
            names = ", ".join(parties.values_list("name", flat=True)[:5])
            raise ValueError(
                f"Multiple parties match '{consignee_name}': {names}. "
                "Please be more specific."
            )
        consignee = parties.first()
        resolved["consignee"] = consignee.id
        resolved["_consignee_name"] = consignee.name

        # -- Weight & pieces ---------------------------------------------
        try:
            resolved["weight"] = str(float(extracted.get("weight", "")))
        except (ValueError, TypeError):
            raise ValueError("Invalid weight value — please provide a number (e.g. 100.5).")
        try:
            resolved["pieces"] = int(str(extracted.get("pieces", "")).replace(",", ""))
        except (ValueError, TypeError):
            raise ValueError("Invalid pieces value — please provide a whole number.")

        # -- Optional: shipper -------------------------------------------
        shipper_name = str(extracted.get("shipper_name", "")).strip()
        if shipper_name:
            shippers = Party.objects.filter(
                tenant=self.tenant, name__icontains=shipper_name
            )
            if shippers.exists():
                s = shippers.first()
                resolved["shipper"] = s.id
                resolved["_shipper_name"] = s.name

        return resolved

    def build_confirmation_summary(self, resolved: dict) -> str:
        lines = [
            "**Create Air Import HAWB**",
            f"- MAWB: {resolved.get('_mawb_no', resolved.get('mawb'))}",
            f"- Consignee: {resolved.get('_consignee_name')}",
            f"- Weight: {resolved.get('weight')} KG",
            f"- Pieces: {resolved.get('pieces')}",
        ]
        if resolved.get("_shipper_name"):
            lines.append(f"- Shipper: {resolved['_shipper_name']}")
        return "\n".join(lines)

    def execute(self, resolved: dict) -> dict:
        from apps.air_import.serializers import AirImportHAWBSerializer

        payload = {
            "mawb": resolved["mawb"],
            "consignee": resolved["consignee"],
            "weight": resolved["weight"],
            "pieces": resolved["pieces"],
        }
        if "shipper" in resolved:
            payload["shipper"] = resolved["shipper"]

        request = _MockRequest(self.user)
        serializer = AirImportHAWBSerializer(
            data=payload, context={"request": request}
        )
        try:
            serializer.is_valid(raise_exception=True)
            hawb = serializer.save()
        except ValidationError as exc:
            raise ValueError(str(exc.detail)) from exc

        return {
            "id": hawb.id,
            "hawb_no": hawb.hawb_no,
            "job_no": hawb.job.job_no if hawb.job else None,
        }

    def success_message(self, result: dict) -> str:
        return (
            f"HAWB **{result['hawb_no']}** created successfully."
            + (f" Job number: **{result['job_no']}**" if result.get("job_no") else "")
        )


class UpdateHAWBStatusHandler(BaseActionHandler):
    """Advance a HAWB through its lifecycle (created → arrived → delivered)."""

    VALID_STATUSES = ("arrived", "delivered")

    required_field_specs = [
        FieldSpec("hawb_no", "HAWB Number", "e.g. HB-2024-001"),
        FieldSpec(
            "new_status",
            "New Status",
            "One of: arrived, delivered",
        ),
    ]

    def resolve_fields(self, extracted: dict) -> dict:
        from apps.air_import.models import AirImportHAWB

        resolved: dict = {}

        hawb_no = str(extracted.get("hawb_no", "")).strip()
        try:
            hawb = AirImportHAWB.objects.select_related("job").get(
                tenant=self.tenant, hawb_no__iexact=hawb_no
            )
        except AirImportHAWB.DoesNotExist:
            raise ValueError(f"HAWB '{hawb_no}' not found.")

        resolved["hawb_id"] = hawb.id
        resolved["_hawb_no"] = hawb.hawb_no
        resolved["_current_status"] = hawb.status

        new_status = str(extracted.get("new_status", "")).strip().lower()
        if new_status not in self.VALID_STATUSES:
            raise ValueError(
                f"Invalid status '{new_status}'. Choose: arrived, delivered."
            )

        order = ["created", "arrived", "delivered"]
        if order.index(new_status) <= order.index(hawb.status):
            raise ValueError(
                f"HAWB is already '{hawb.status}' — cannot move to '{new_status}'."
            )

        resolved["new_status"] = new_status
        resolved["note"] = str(extracted.get("note", "")).strip()[:512]
        return resolved

    def build_confirmation_summary(self, resolved: dict) -> str:
        return (
            f"**Update HAWB Status**\n"
            f"- HAWB: {resolved['_hawb_no']}\n"
            f"- From: {resolved['_current_status']}\n"
            f"- To: {resolved['new_status']}\n"
            + (f"- Note: {resolved['note']}" if resolved.get("note") else "")
        )

    def execute(self, resolved: dict) -> dict:
        from apps.air_import.models import (
            AirImportHAWB,
            AirImportStatusHistory,
        )
        from apps.air_import.services.jobs import sync_job_status_from_hawb_status

        with transaction.atomic():
            hawb = AirImportHAWB.objects.select_for_update().get(
                id=resolved["hawb_id"]
            )
            old_status = hawb.status
            hawb.status = resolved["new_status"]
            hawb.save(update_fields=["status", "updated_at"])

            AirImportStatusHistory.objects.create(
                hawb=hawb,
                from_status=old_status,
                to_status=resolved["new_status"],
                changed_by=self.user,
                note=resolved.get("note", ""),
            )
            sync_job_status_from_hawb_status(
                job=hawb.job, hawb_status=resolved["new_status"]
            )

        return {"id": hawb.id, "hawb_no": hawb.hawb_no, "status": hawb.status}

    def success_message(self, result: dict) -> str:
        return f"HAWB **{result['hawb_no']}** status updated to **{result['status']}**."
