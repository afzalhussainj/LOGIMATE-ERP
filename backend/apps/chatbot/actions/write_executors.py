"""
Phase 20 write executors for operational create/update actions.

Each executor:
  - Accepts (user, tenant) at construction
  - execute(payload: dict) -> {"reply": str, "data": dict | None}
  - Is registered in WRITE_EXECUTOR_REGISTRY at the bottom of this module
  - Never calls the LLM — all logic is deterministic
  - Runs inside a transaction (via the serializer or explicitly)
  - Returns user-friendly error messages, never raw DRF error dicts
"""

from __future__ import annotations

import logging

from django.db import IntegrityError

from apps.chatbot.actions.read_executors import BaseReadExecutor

logger = logging.getLogger(__name__)


# ── Shared helpers ────────────────────────────────────────────────────── #

class _MockRequest:
    """Minimal request stand-in so serializers can access request.user.tenant."""

    def __init__(self, user):
        self.user = user


def _resolve_party(tenant, name_hint: str):
    """
    Resolve a Party by display_name__icontains.

    Raises ValueError with a user-friendly message when 0 or >1 records match.
    """
    from apps.foundation.models import Party

    qs = Party.objects.filter(tenant=tenant, display_name__icontains=name_hint)
    count = qs.count()
    if count == 0:
        raise ValueError(f"Party '{name_hint}' not found. Check the name and try again.")
    if count > 1:
        names = ", ".join(qs.values_list("display_name", flat=True)[:5])
        raise ValueError(
            f"Multiple parties match '{name_hint}': {names}. "
            "Please use a more specific name."
        )
    return qs.first()


def _flatten_errors(detail) -> str:
    """Recursively convert a DRF ValidationError detail dict/list into a plain string."""
    if isinstance(detail, str):
        return detail
    if isinstance(detail, list):
        return " ".join(_flatten_errors(item) for item in detail if item)
    if isinstance(detail, dict):
        parts = []
        for key, value in detail.items():
            msg = _flatten_errors(value)
            if msg:
                parts.append(msg if key == "non_field_errors" else f"{key}: {msg}")
        return " | ".join(parts)
    return str(detail)


def _str(value) -> str:
    return str(value or "").strip()


# ── 1. CreateAirImportHAWBExecutor ────────────────────────────────────── #

class CreateAirImportHAWBExecutor(BaseReadExecutor):
    def execute(self, payload: dict) -> dict:
        from apps.air_import.models import AirImportMAWB
        from apps.air_import.serializers import AirImportHAWBSerializer

        mawb_no = _str(payload.get("mawb_no"))
        hawb_no = _str(payload.get("hawb_no"))
        consignee_name = _str(payload.get("consignee_name"))

        if not mawb_no:
            return {"reply": "Please provide the MAWB number."}
        if not hawb_no:
            return {"reply": "Please provide the HAWB number."}
        if not consignee_name:
            return {"reply": "Please provide the consignee name."}

        try:
            mawb = AirImportMAWB.objects.get(tenant=self.tenant, mawb_no__iexact=mawb_no)
        except AirImportMAWB.DoesNotExist:
            return {"reply": f"MAWB '{mawb_no}' not found."}

        try:
            consignee = _resolve_party(self.tenant, consignee_name)
        except ValueError as exc:
            return {"reply": str(exc)}

        shipper = None
        shipper_name = _str(payload.get("shipper_name"))
        if shipper_name:
            try:
                shipper = _resolve_party(self.tenant, shipper_name)
            except ValueError as exc:
                return {"reply": str(exc)}

        data: dict = {"mawb": mawb.id, "hawb_no": hawb_no, "consignee": consignee.id}
        if shipper:
            data["shipper"] = shipper.id
        if payload.get("weight") is not None:
            data["weight"] = payload["weight"]
        if payload.get("pieces") is not None:
            data["pieces"] = payload["pieces"]

        req = _MockRequest(self.user)
        ser = AirImportHAWBSerializer(data=data, context={"request": req})
        if not ser.is_valid():
            return {"reply": _flatten_errors(ser.errors)}

        try:
            hawb = ser.save()
        except IntegrityError:
            return {"reply": f"HAWB number '{hawb_no}' already exists under this tenant."}
        except Exception as exc:
            logger.warning("CreateAirImportHAWB failed: %s", exc)
            return {"reply": f"Could not create HAWB: {exc}"}

        job_no = hawb.job.job_no if hawb.job_id else "N/A"
        return {
            "reply": (
                f"Air import HAWB **{hawb.hawb_no}** created successfully.\n"
                f"- MAWB: {mawb.mawb_no}\n"
                f"- Linked job: {job_no}\n"
                f"- Consignee: {consignee.display_name}"
            ),
            "data": {
                "type": "created_entity",
                "entity": "AirImportHAWB",
                "id": hawb.id,
                "hawb_no": hawb.hawb_no,
                "job_no": job_no,
                "mawb_no": mawb.mawb_no,
            },
        }


# ── 2. CreateAirExportHAWBExecutor ────────────────────────────────────── #

class CreateAirExportHAWBExecutor(BaseReadExecutor):
    def execute(self, payload: dict) -> dict:
        from apps.air_export.models import AirExportMAWB
        from apps.air_export.serializers import AirExportHAWBSerializer

        mawb_no = _str(payload.get("mawb_no"))
        hawb_no = _str(payload.get("hawb_no"))
        consignee_name = _str(payload.get("consignee_name"))

        if not mawb_no:
            return {"reply": "Please provide the air export MAWB number."}
        if not hawb_no:
            return {"reply": "Please provide the HAWB number."}
        if not consignee_name:
            return {"reply": "Please provide the consignee name."}

        try:
            mawb = AirExportMAWB.objects.select_related("job").get(
                tenant=self.tenant, mawb_no__iexact=mawb_no
            )
        except AirExportMAWB.DoesNotExist:
            return {"reply": f"Air export MAWB '{mawb_no}' not found."}

        if not mawb.job_id:
            return {"reply": f"MAWB '{mawb_no}' has no linked job."}

        try:
            consignee = _resolve_party(self.tenant, consignee_name)
        except ValueError as exc:
            return {"reply": str(exc)}

        shipper = None
        shipper_name = _str(payload.get("shipper_name"))
        if shipper_name:
            try:
                shipper = _resolve_party(self.tenant, shipper_name)
            except ValueError as exc:
                return {"reply": str(exc)}

        data: dict = {
            "mawb": mawb.id,
            "job": mawb.job_id,
            "hawb_no": hawb_no,
            "consignee": consignee.id,
        }
        if shipper:
            data["shipper"] = shipper.id
        if payload.get("weight") is not None:
            data["weight"] = payload["weight"]
        if payload.get("pieces") is not None:
            data["pieces"] = payload["pieces"]

        req = _MockRequest(self.user)
        ser = AirExportHAWBSerializer(data=data, context={"request": req})
        if not ser.is_valid():
            return {"reply": _flatten_errors(ser.errors)}

        try:
            hawb = ser.save()
        except IntegrityError:
            return {"reply": f"HAWB number '{hawb_no}' already exists under this tenant."}
        except Exception as exc:
            logger.warning("CreateAirExportHAWB failed: %s", exc)
            return {"reply": f"Could not create HAWB: {exc}"}

        job_no = mawb.job.job_no
        return {
            "reply": (
                f"Air export HAWB **{hawb.hawb_no}** created.\n"
                f"- MAWB: {mawb.mawb_no}\n"
                f"- Job: {job_no}\n"
                f"- Consignee: {consignee.display_name}"
            ),
            "data": {
                "type": "created_entity",
                "entity": "AirExportHAWB",
                "id": hawb.id,
                "hawb_no": hawb.hawb_no,
                "job_no": job_no,
                "mawb_no": mawb.mawb_no,
            },
        }


# ── 3. CreateSeaImportHBLExecutor ─────────────────────────────────────── #

class CreateSeaImportHBLExecutor(BaseReadExecutor):
    def execute(self, payload: dict) -> dict:
        from apps.sea_import.models import SeaImportMBL
        from apps.sea_import.serializers import SeaImportHBLSerializer

        mbl_no = _str(payload.get("mbl_no"))
        hbl_no = _str(payload.get("hbl_no"))
        shipper_name = _str(payload.get("shipper_name"))
        consignee_name = _str(payload.get("consignee_name"))

        if not mbl_no:
            return {"reply": "Please provide the MBL number."}
        if not hbl_no:
            return {"reply": "Please provide the HBL number."}
        if not shipper_name:
            return {"reply": "Please provide the shipper name."}
        if not consignee_name:
            return {"reply": "Please provide the consignee name."}

        try:
            mbl = SeaImportMBL.objects.select_related("booking__job").get(
                tenant=self.tenant, mbl_no__iexact=mbl_no
            )
        except SeaImportMBL.DoesNotExist:
            return {"reply": f"MBL '{mbl_no}' not found."}

        try:
            shipper = _resolve_party(self.tenant, shipper_name)
        except ValueError as exc:
            return {"reply": str(exc)}

        try:
            consignee = _resolve_party(self.tenant, consignee_name)
        except ValueError as exc:
            return {"reply": str(exc)}

        data: dict = {
            "mbl": mbl.id,
            "hbl_no": hbl_no,
            "shipper": shipper.id,
            "consignee": consignee.id,
        }
        if payload.get("gross_weight") is not None:
            data["gross_weight"] = payload["gross_weight"]
        if payload.get("packages") is not None:
            data["packages"] = payload["packages"]

        req = _MockRequest(self.user)
        ser = SeaImportHBLSerializer(data=data, context={"request": req})
        if not ser.is_valid():
            return {"reply": _flatten_errors(ser.errors)}

        try:
            hbl = ser.save()
        except IntegrityError:
            return {"reply": f"HBL number '{hbl_no}' already exists under this tenant."}
        except Exception as exc:
            logger.warning("CreateSeaImportHBL failed: %s", exc)
            return {"reply": f"Could not create HBL: {exc}"}

        job_no = hbl.job.job_no if hbl.job_id else "N/A"
        return {
            "reply": (
                f"Sea import HBL **{hbl.hbl_no}** created.\n"
                f"- MBL: {mbl.mbl_no}\n"
                f"- Job: {job_no}\n"
                f"- Shipper: {shipper.display_name}\n"
                f"- Consignee: {consignee.display_name}"
            ),
            "data": {
                "type": "created_entity",
                "entity": "SeaImportHBL",
                "id": hbl.id,
                "hbl_no": hbl.hbl_no,
                "job_no": job_no,
                "mbl_no": mbl.mbl_no,
            },
        }


# ── 4. CreateSeaExportBookingExecutor ─────────────────────────────────── #

class CreateSeaExportBookingExecutor(BaseReadExecutor):
    def execute(self, payload: dict) -> dict:
        from apps.sea_export.models import SeaExportPort
        from apps.sea_export.serializers import SeaExportBookingSerializer

        customer_name = _str(payload.get("customer_name"))
        shipper_name = _str(payload.get("shipper_name"))
        pol_code = _str(payload.get("pol_code"))
        pod_code = _str(payload.get("pod_code"))
        booking_date = _str(payload.get("booking_date"))

        if not customer_name:
            return {"reply": "Please provide the customer name."}
        if not shipper_name:
            return {"reply": "Please provide the shipper name."}
        if not pol_code:
            return {"reply": "Please provide the port of loading (pol_code)."}
        if not pod_code:
            return {"reply": "Please provide the port of discharge (pod_code)."}
        if not booking_date:
            return {"reply": "Please provide the booking date (YYYY-MM-DD)."}

        try:
            customer = _resolve_party(self.tenant, customer_name)
        except ValueError as exc:
            return {"reply": str(exc)}

        try:
            shipper = _resolve_party(self.tenant, shipper_name)
        except ValueError as exc:
            return {"reply": str(exc)}

        pol = SeaExportPort.objects.filter(
            tenant=self.tenant, code__iexact=pol_code
        ).first()
        if not pol:
            return {"reply": f"Port of loading '{pol_code}' not found."}

        pod = SeaExportPort.objects.filter(
            tenant=self.tenant, code__iexact=pod_code
        ).first()
        if not pod:
            return {"reply": f"Port of discharge '{pod_code}' not found."}

        data: dict = {
            "customer": customer.id,
            "shipper": shipper.id,
            "pol": pol.id,
            "pod": pod.id,
            "booking_date": booking_date,
        }
        for opt in ("freight_type", "service_type", "incoterms", "notes", "final_destination"):
            val = _str(payload.get(opt))
            if val:
                data[opt] = val

        req = _MockRequest(self.user)
        ser = SeaExportBookingSerializer(data=data, context={"request": req})
        if not ser.is_valid():
            return {"reply": _flatten_errors(ser.errors)}

        try:
            booking = ser.save()
        except Exception as exc:
            logger.warning("CreateSeaExportBooking failed: %s", exc)
            return {"reply": f"Could not create booking: {exc}"}

        job_no = booking.job.job_no if booking.job_id else "N/A"
        return {
            "reply": (
                f"Sea export booking **{booking.booking_no}** created.\n"
                f"- Customer: {customer.display_name}\n"
                f"- POL → POD: {pol.code} → {pod.code}\n"
                f"- Job: {job_no}"
            ),
            "data": {
                "type": "created_entity",
                "entity": "SeaExportBooking",
                "id": booking.id,
                "booking_no": booking.booking_no,
                "job_no": job_no,
                "pol": pol.code,
                "pod": pod.code,
            },
        }


# ── 5. UpdateShipmentStatusExecutor ───────────────────────────────────── #

_VALID_STATUSES: dict[str, frozenset[str]] = {
    "air_import": frozenset({"created", "arrived", "delivered"}),
    "air_export": frozenset({"draft", "booked", "shipped", "completed"}),
    "trucking": frozenset({"assigned", "picked_up", "in_transit", "delivered", "completed"}),
}


class UpdateShipmentStatusExecutor(BaseReadExecutor):
    def execute(self, payload: dict) -> dict:
        module = _str(payload.get("module")).lower()
        reference_no = _str(payload.get("reference_no"))
        new_status = _str(payload.get("new_status")).lower()

        if not module:
            return {"reply": "Please specify the module (air_import, air_export, or trucking)."}
        if not reference_no:
            return {"reply": "Please provide the reference number (HAWB or trip number)."}
        if not new_status:
            return {"reply": "Please provide the new status."}

        valid = _VALID_STATUSES.get(module)
        if valid is None:
            supported = ", ".join(sorted(_VALID_STATUSES))
            return {"reply": f"Module '{module}' is not supported. Supported: {supported}."}
        if new_status not in valid:
            return {
                "reply": (
                    f"Status '{new_status}' is not valid for {module}. "
                    f"Valid values: {', '.join(sorted(valid))}."
                )
            }

        if module == "air_import":
            return self._update_air_import(reference_no, new_status)
        if module == "air_export":
            return self._update_air_export(reference_no, new_status)
        if module == "trucking":
            return self._update_trucking(reference_no, new_status)

        return {"reply": f"Module '{module}' is not yet implemented."}

    def _update_air_import(self, hawb_no: str, new_status: str) -> dict:
        from apps.air_import.models import AirImportHAWB

        try:
            hawb = AirImportHAWB.objects.select_related("job").get(
                tenant=self.tenant, hawb_no__iexact=hawb_no
            )
        except AirImportHAWB.DoesNotExist:
            return {"reply": f"Air import HAWB '{hawb_no}' not found."}

        old_status = hawb.status
        hawb.status = new_status
        hawb.save()
        job_no = hawb.job.job_no if hawb.job_id else "N/A"
        return {
            "reply": (
                f"HAWB **{hawb.hawb_no}** status updated: "
                f"{old_status} → {new_status}\n- Job: {job_no}"
            ),
            "data": {
                "type": "status_updated",
                "entity": "AirImportHAWB",
                "id": hawb.id,
                "reference_no": hawb.hawb_no,
                "old_status": old_status,
                "new_status": new_status,
                "job_no": job_no,
            },
        }

    def _update_air_export(self, hawb_no: str, new_status: str) -> dict:
        from apps.air_export.models import AirExportHAWB

        try:
            hawb = AirExportHAWB.objects.select_related("job").get(
                tenant=self.tenant, hawb_no__iexact=hawb_no
            )
        except AirExportHAWB.DoesNotExist:
            return {"reply": f"Air export HAWB '{hawb_no}' not found."}

        old_status = hawb.status
        hawb.status = new_status
        hawb.save()
        job_no = hawb.job.job_no if hawb.job_id else "N/A"
        return {
            "reply": (
                f"Air export HAWB **{hawb.hawb_no}** status updated: "
                f"{old_status} → {new_status}\n- Job: {job_no}"
            ),
            "data": {
                "type": "status_updated",
                "entity": "AirExportHAWB",
                "id": hawb.id,
                "reference_no": hawb.hawb_no,
                "old_status": old_status,
                "new_status": new_status,
                "job_no": job_no,
            },
        }

    def _update_trucking(self, trip_no: str, new_status: str) -> dict:
        from apps.trucking.models import TruckingTrip

        try:
            trip = TruckingTrip.objects.select_related("trucking_container__job").get(
                tenant=self.tenant, trip_no__iexact=trip_no
            )
        except TruckingTrip.DoesNotExist:
            return {"reply": f"Trucking trip '{trip_no}' not found."}

        old_status = trip.status
        trip.status = new_status
        trip.save()
        job_no = (
            trip.trucking_container.job.job_no
            if trip.trucking_container_id
            else "N/A"
        )
        return {
            "reply": (
                f"Trucking trip **{trip.trip_no}** status updated: "
                f"{old_status} → {new_status}\n- Job: {job_no}"
            ),
            "data": {
                "type": "status_updated",
                "entity": "TruckingTrip",
                "id": trip.id,
                "reference_no": trip.trip_no,
                "old_status": old_status,
                "new_status": new_status,
                "job_no": job_no,
            },
        }


# ── 6. CreateTruckingTripExecutor ─────────────────────────────────────── #

class CreateTruckingTripExecutor(BaseReadExecutor):
    def execute(self, payload: dict) -> dict:
        from apps.foundation.models import Job, JobModuleType
        from apps.trucking.models import TruckingContainer, TruckingDriver, TruckingVehicle
        from apps.trucking.serializers import TruckingTripSerializer

        job_no = _str(payload.get("job_no"))
        container_no = _str(payload.get("container_no"))
        truck_no = _str(payload.get("truck_no"))
        driver_name = _str(payload.get("driver_name"))
        pickup_location = _str(payload.get("pickup_location"))
        delivery_location = _str(payload.get("delivery_location"))

        if not job_no:
            return {"reply": "Please provide the job number."}
        if not container_no:
            return {"reply": "Please provide the container number."}
        if not truck_no:
            return {"reply": "Please provide the truck number."}
        if not driver_name:
            return {"reply": "Please provide the driver name."}
        if not pickup_location:
            return {"reply": "Please provide the pickup location."}
        if not delivery_location:
            return {"reply": "Please provide the delivery location."}

        try:
            job = Job.objects.select_related("primary_customer").get(
                tenant=self.tenant,
                job_no__iexact=job_no,
                module_type=JobModuleType.TRUCKING,
            )
        except Job.DoesNotExist:
            return {
                "reply": f"Trucking job '{job_no}' not found "
                         "(must be a TRUCKING module job)."
            }

        if not job.primary_customer_id:
            return {"reply": f"Job '{job_no}' has no primary customer — cannot create trip."}

        tc, _ = TruckingContainer.objects.get_or_create(
            tenant=self.tenant,
            job=job,
            container_no=container_no,
        )

        vehicle = TruckingVehicle.objects.filter(
            tenant=self.tenant, truck_no__iexact=truck_no
        ).first()
        if not vehicle:
            return {"reply": f"Vehicle with truck number '{truck_no}' not found."}

        driver_qs = TruckingDriver.objects.filter(
            tenant=self.tenant, full_name__icontains=driver_name
        )
        if not driver_qs.exists():
            return {"reply": f"Driver '{driver_name}' not found."}
        if driver_qs.count() > 1:
            names = ", ".join(driver_qs.values_list("full_name", flat=True)[:5])
            return {
                "reply": f"Multiple drivers match '{driver_name}': {names}. "
                         "Please be more specific."
            }
        driver = driver_qs.first()

        data: dict = {
            "trucking_container": tc.id,
            "customer_party": job.primary_customer_id,
            "vehicle": vehicle.id,
            "driver": driver.id,
            "pickup_location": pickup_location,
            "delivery_location": delivery_location,
        }
        notes = _str(payload.get("notes"))
        if notes:
            data["notes"] = notes
        planned = _str(payload.get("planned_dispatch_at"))
        if planned:
            data["planned_dispatch_at"] = planned

        req = _MockRequest(self.user)
        ser = TruckingTripSerializer(data=data, context={"request": req})
        if not ser.is_valid():
            return {"reply": _flatten_errors(ser.errors)}

        try:
            trip = ser.save()
        except Exception as exc:
            logger.warning("CreateTruckingTrip failed: %s", exc)
            return {"reply": f"Could not create trip: {exc}"}

        return {
            "reply": (
                f"Trucking trip **{trip.trip_no}** created.\n"
                f"- Job: {job_no} | Container: {container_no}\n"
                f"- Driver: {driver.full_name} | Vehicle: {vehicle.truck_no}\n"
                f"- {pickup_location} → {delivery_location}"
            ),
            "data": {
                "type": "created_entity",
                "entity": "TruckingTrip",
                "id": trip.id,
                "trip_no": trip.trip_no,
                "job_no": job_no,
                "container_no": container_no,
            },
        }


# ── 7. CreateWarehouseInwardExecutor ──────────────────────────────────── #

class CreateWarehouseInwardExecutor(BaseReadExecutor):
    def execute(self, payload: dict) -> dict:
        from apps.foundation.models import Job, JobModuleType
        from apps.warehouse.models import WarehouseLocation
        from apps.warehouse.serializers import WarehouseInwardSerializer

        job_no = _str(payload.get("job_no"))
        inward_date = _str(payload.get("inward_date"))
        item_description = _str(payload.get("item_description"))
        quantity = payload.get("quantity")
        location_code = _str(payload.get("location_code"))

        if not job_no:
            return {"reply": "Please provide the job number."}
        if not inward_date:
            return {"reply": "Please provide the inward date (YYYY-MM-DD)."}
        if not item_description:
            return {"reply": "Please provide the item description."}
        if quantity is None:
            return {"reply": "Please provide the quantity."}
        if not location_code:
            return {"reply": "Please provide the warehouse location code."}

        try:
            job = Job.objects.get(
                tenant=self.tenant,
                job_no__iexact=job_no,
                module_type=JobModuleType.WAREHOUSE,
            )
        except Job.DoesNotExist:
            return {
                "reply": f"Warehouse job '{job_no}' not found "
                         "(must be a WAREHOUSE module job)."
            }

        location = WarehouseLocation.objects.filter(
            tenant=self.tenant,
            location_code__icontains=location_code,
            is_active=True,
        ).first()
        if not location:
            return {
                "reply": f"Warehouse location '{location_code}' not found or inactive."
            }

        line: dict = {
            "description_create": item_description,
            "quantity": quantity,
            "location": location.id,
        }
        if payload.get("weight_kg") is not None:
            line["weight_kg"] = payload["weight_kg"]
        if payload.get("cbm") is not None:
            line["cbm"] = payload["cbm"]
        if payload.get("packages") is not None:
            line["packages"] = payload["packages"]

        data: dict = {
            "job": job.id,
            "inward_date": inward_date,
            "lines": [line],
        }
        notes = _str(payload.get("notes"))
        if notes:
            data["notes"] = notes
        bill_ref = _str(payload.get("bill_reference"))
        if bill_ref:
            data["bill_reference"] = bill_ref

        req = _MockRequest(self.user)
        ser = WarehouseInwardSerializer(data=data, context={"request": req})
        if not ser.is_valid():
            return {"reply": _flatten_errors(ser.errors)}

        try:
            inward = ser.save()
        except Exception as exc:
            logger.warning("CreateWarehouseInward failed: %s", exc)
            return {"reply": f"Could not create inward: {exc}"}

        return {
            "reply": (
                f"Warehouse inward **{inward.inward_no}** created (DRAFT).\n"
                f"- Job: {job_no}\n"
                f"- Item: {item_description[:80]}\n"
                f"- Qty: {quantity} @ {location.location_code}"
            ),
            "data": {
                "type": "created_entity",
                "entity": "WarehouseInward",
                "id": inward.id,
                "inward_no": inward.inward_no,
                "job_no": job_no,
                "location_code": location.location_code,
            },
        }


# ── Registry ──────────────────────────────────────────────────────────── #

WRITE_EXECUTOR_REGISTRY: dict[str, type[BaseReadExecutor]] = {
    "create_air_import_hawb": CreateAirImportHAWBExecutor,
    "create_air_export_hawb": CreateAirExportHAWBExecutor,
    "create_sea_import_hbl": CreateSeaImportHBLExecutor,
    "create_sea_export_booking": CreateSeaExportBookingExecutor,
    "update_shipment_status": UpdateShipmentStatusExecutor,
    "create_trucking_trip": CreateTruckingTripExecutor,
    "create_warehouse_inward": CreateWarehouseInwardExecutor,
}
