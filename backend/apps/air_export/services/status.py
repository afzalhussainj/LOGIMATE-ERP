"""Strict single-step status transitions for Air Export."""

from __future__ import annotations

from rest_framework.exceptions import ValidationError

from apps.air_export.models import AirExportHAWBStatus, AirExportMAWBStatus

MAWB_FLOW = [
    AirExportMAWBStatus.SHIPMENT_READY,
    AirExportMAWBStatus.MAWB_RECEIVED,
    AirExportMAWBStatus.BOOKED,
    AirExportMAWBStatus.SHIPPED,
    AirExportMAWBStatus.COMPLETED,
]

HAWB_FLOW = [
    AirExportHAWBStatus.DRAFT,
    AirExportHAWBStatus.BOOKED,
    AirExportHAWBStatus.SHIPPED,
    AirExportHAWBStatus.COMPLETED,
]


def assert_next_mawb_status(old: str, new: str) -> None:
    if old == new:
        return
    try:
        i_old = MAWB_FLOW.index(old)
        i_new = MAWB_FLOW.index(new)
    except ValueError as err:
        raise ValidationError({"status": "Invalid MAWB status."}) from err
    if i_new != i_old + 1:
        raise ValidationError({"status": "MAWB status must advance one step at a time."})


def assert_next_hawb_status(old: str, new: str) -> None:
    if old == new:
        return
    try:
        i_old = HAWB_FLOW.index(old)
        i_new = HAWB_FLOW.index(new)
    except ValueError as err:
        raise ValidationError({"status": "Invalid HAWB status."}) from err
    if i_new != i_old + 1:
        raise ValidationError({"status": "HAWB status must advance one step at a time."})


def mawb_is_locked(mawb_status: str) -> bool:
    return mawb_status in (AirExportMAWBStatus.SHIPPED, AirExportMAWBStatus.COMPLETED)
