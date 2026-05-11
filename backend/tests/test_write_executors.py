"""
Tests for Phase 20: Write action executors.

All tests use executor classes directly or via the AgentEngine pipeline with
MockAIProvider.  No real AI API key is required.

Scenarios:
  1.  create_air_import_hawb — happy path (HAWB + auto-job created)
  2.  create_air_import_hawb — MAWB not found
  3.  create_air_import_hawb — consignee party not found
  4.  create_air_import_hawb — ambiguous party (multiple matches)
  5.  create_air_export_hawb — happy path
  6.  create_air_export_hawb — MAWB not found
  7.  create_sea_import_hbl  — happy path
  8.  create_sea_import_hbl  — MBL not found
  9.  create_sea_export_booking — happy path (booking + auto-job created)
  10. create_sea_export_booking — port not found
  11. update_shipment_status  — air_import happy path
  12. update_shipment_status  — invalid status value
  13. update_shipment_status  — document not found
  14. update_shipment_status  — unsupported module
  15. create_trucking_trip    — happy path
  16. create_trucking_trip    — wrong module (non-TRUCKING job)
  17. create_warehouse_inward — happy path
  18. create_warehouse_inward — location not found
  19. engine routes write action through Phase 20 executor (smoke test)
  20. engine returns PERMISSION_DENIED for write action without permission
"""

from __future__ import annotations

from datetime import date

import pytest

from apps.chatbot.actions.write_executors import (
    CreateAirExportHAWBExecutor,
    CreateAirImportHAWBExecutor,
    CreateSeaExportBookingExecutor,
    CreateSeaImportHBLExecutor,
    CreateTruckingTripExecutor,
    CreateWarehouseInwardExecutor,
    UpdateShipmentStatusExecutor,
)
from apps.chatbot.agent_engine import AgentEngine
from apps.chatbot.ai_provider import IntentResult, MockAIProvider
from apps.chatbot.models import ChatbotConversation, MessageState
from apps.foundation.models import Currency, Job, JobModuleType, JobStatus, Party, TradeDirection
from apps.members.models import User
from apps.rbac.models import Permission, Role, RolePermission, UserRole
from apps.tenants.models import Tenant


# ── Shared fixtures ───────────────────────────────────────────────────── #


@pytest.fixture
def tenant(db):
    return Tenant.objects.create(
        name="WriteExecTest",
        slug="write-exec-test",
        is_active=True,
        contact_email="write@test.com",
    )


@pytest.fixture
def owner(db, tenant):
    return User.objects.create_user(
        email="owner@write.test",
        username="write_owner",
        password="pass",
        account_type="TENANT_OWNER",
        tenant=tenant,
    )


@pytest.fixture
def curr(db, tenant):
    return Currency.objects.create(
        tenant=tenant, code="USD", name="US Dollar", decimal_places=2
    )


@pytest.fixture
def customer(db, tenant, curr):
    return Party.objects.create(
        tenant=tenant,
        code="C-WX",
        display_name="Write Test Customer",
        party_role_keys=["customer"],
        currency=curr,
    )


@pytest.fixture
def shipper(db, tenant, curr):
    return Party.objects.create(
        tenant=tenant,
        code="S-WX",
        display_name="Write Test Shipper",
        party_role_keys=["shipper"],
        currency=curr,
    )


# ── Air Import HAWB fixtures ──────────────────────────────────────────── #


@pytest.fixture
def ai_mawb(db, tenant):
    from apps.air_import.models import AirImportMAWB

    return AirImportMAWB.objects.create(tenant=tenant, mawb_no="MH-W-001")


# ── Air Export HAWB fixtures ──────────────────────────────────────────── #


@pytest.fixture
def ae_job(db, tenant, customer):
    return Job.objects.create(
        tenant=tenant,
        job_no="J-AE-W-001",
        module_type=JobModuleType.AIR_EXPORT,
        status=JobStatus.OPEN,
        direction=TradeDirection.EXPORT,
        primary_customer=customer,
    )


@pytest.fixture
def ae_mawb(db, tenant, ae_job):
    from apps.air_export.models import AirExportMAWB

    return AirExportMAWB.objects.create(
        tenant=tenant, job=ae_job, mawb_no="MX-W-001"
    )


# ── Sea Import HBL fixtures ───────────────────────────────────────────── #


@pytest.fixture
def si_job(db, tenant, customer):
    return Job.objects.create(
        tenant=tenant,
        job_no="J-SI-W-001",
        module_type=JobModuleType.SEA_IMPORT,
        status=JobStatus.OPEN,
        direction=TradeDirection.IMPORT,
        primary_customer=customer,
    )


@pytest.fixture
def si_booking(db, tenant, customer, si_job):
    from apps.sea_import.models import SeaImportBooking, SeaImportBookingWorkflow

    return SeaImportBooking.objects.create(
        tenant=tenant,
        booking_no="BK-W-001",
        booking_date=date.today(),
        customer=customer,
        job=si_job,
        workflow_stage=SeaImportBookingWorkflow.BOOKING_CREATED,
    )


@pytest.fixture
def si_mbl(db, tenant, customer, si_booking):
    from apps.sea_import.models import SeaImportMBL, SeaImportPort

    pol = SeaImportPort.objects.create(tenant=tenant, code="SGSIN-I", name="Singapore")
    pod = SeaImportPort.objects.create(tenant=tenant, code="PKKAR-I", name="Karachi")
    return SeaImportMBL.objects.create(
        tenant=tenant,
        booking=si_booking,
        mbl_no="MBL-W-001",
        shipping_line=customer,
        pol=pol,
        pod=pod,
    )


# ── Sea Export Booking fixtures ───────────────────────────────────────── #


@pytest.fixture
def se_pol(db, tenant):
    from apps.sea_export.models import SeaExportPort

    return SeaExportPort.objects.create(
        tenant=tenant, code="SGSIN", name="Singapore"
    )


@pytest.fixture
def se_pod(db, tenant):
    from apps.sea_export.models import SeaExportPort

    return SeaExportPort.objects.create(
        tenant=tenant, code="PKKAR", name="Karachi"
    )


# ── Trucking fixtures ─────────────────────────────────────────────────── #


@pytest.fixture
def trk_job(db, tenant, customer):
    return Job.objects.create(
        tenant=tenant,
        job_no="J-TRK-W-001",
        module_type=JobModuleType.TRUCKING,
        status=JobStatus.OPEN,
        direction=TradeDirection.IMPORT,
        primary_customer=customer,
    )


@pytest.fixture
def trk_vehicle(db, tenant):
    from apps.trucking.models import TruckingVehicle

    return TruckingVehicle.objects.create(tenant=tenant, truck_no="TRK-001")


@pytest.fixture
def trk_driver(db, tenant):
    from apps.trucking.models import TruckingDriver

    return TruckingDriver.objects.create(tenant=tenant, full_name="Ahmed Ali")


# ── Warehouse fixtures ────────────────────────────────────────────────── #


@pytest.fixture
def wh_job(db, tenant, customer):
    return Job.objects.create(
        tenant=tenant,
        job_no="J-WH-W-001",
        module_type=JobModuleType.WAREHOUSE,
        status=JobStatus.OPEN,
        direction=TradeDirection.IMPORT,
        primary_customer=customer,
    )


@pytest.fixture
def wh_location(db, tenant):
    from apps.warehouse.models import WarehouseLocation

    return WarehouseLocation.objects.create(
        tenant=tenant,
        location_code="A-01",
        is_active=True,
    )


# ── 1. create_air_import_hawb — happy path ───────────────────────────── #


@pytest.mark.django_db
def test_create_air_import_hawb_happy_path(owner, tenant, customer, ai_mawb):
    executor = CreateAirImportHAWBExecutor(owner, tenant)
    result = executor.execute({
        "mawb_no": "MH-W-001",
        "hawb_no": "HW-W-001",
        "consignee_name": "Write Test Customer",
    })

    assert "data" in result
    data = result["data"]
    assert data["type"] == "created_entity"
    assert data["entity"] == "AirImportHAWB"
    assert data["hawb_no"] == "HW-W-001"
    assert data["mawb_no"] == "MH-W-001"
    assert data["job_no"] != "N/A"
    assert "HW-W-001" in result["reply"]


# ── 2. create_air_import_hawb — MAWB not found ───────────────────────── #


@pytest.mark.django_db
def test_create_air_import_hawb_mawb_not_found(owner, tenant, customer):
    executor = CreateAirImportHAWBExecutor(owner, tenant)
    result = executor.execute({
        "mawb_no": "MH-GHOST",
        "hawb_no": "HW-001",
        "consignee_name": "Write Test Customer",
    })

    assert "data" not in result or result.get("data") is None
    assert "not found" in result["reply"].lower()


# ── 3. create_air_import_hawb — consignee not found ──────────────────── #


@pytest.mark.django_db
def test_create_air_import_hawb_consignee_not_found(owner, tenant, ai_mawb):
    executor = CreateAirImportHAWBExecutor(owner, tenant)
    result = executor.execute({
        "mawb_no": "MH-W-001",
        "hawb_no": "HW-001",
        "consignee_name": "Ghost Party XYZ",
    })

    assert "not found" in result["reply"].lower()


# ── 4. create_air_import_hawb — ambiguous party ───────────────────────── #


@pytest.mark.django_db
def test_create_air_import_hawb_ambiguous_party(db, owner, tenant, curr, ai_mawb):
    Party.objects.create(
        tenant=tenant, code="P-A1", display_name="Ambiguous Corp Alpha",
        party_role_keys=["customer"], currency=curr,
    )
    Party.objects.create(
        tenant=tenant, code="P-A2", display_name="Ambiguous Corp Beta",
        party_role_keys=["customer"], currency=curr,
    )

    executor = CreateAirImportHAWBExecutor(owner, tenant)
    result = executor.execute({
        "mawb_no": "MH-W-001",
        "hawb_no": "HW-001",
        "consignee_name": "Ambiguous Corp",
    })

    assert "multiple" in result["reply"].lower() or "specific" in result["reply"].lower()


# ── 5. create_air_export_hawb — happy path ───────────────────────────── #


@pytest.mark.django_db
def test_create_air_export_hawb_happy_path(owner, tenant, customer, ae_mawb):
    executor = CreateAirExportHAWBExecutor(owner, tenant)
    result = executor.execute({
        "mawb_no": "MX-W-001",
        "hawb_no": "HX-W-001",
        "consignee_name": "Write Test Customer",
    })

    assert "data" in result
    data = result["data"]
    assert data["type"] == "created_entity"
    assert data["entity"] == "AirExportHAWB"
    assert data["hawb_no"] == "HX-W-001"
    assert "HX-W-001" in result["reply"]


# ── 6. create_air_export_hawb — MAWB not found ───────────────────────── #


@pytest.mark.django_db
def test_create_air_export_hawb_mawb_not_found(owner, tenant, customer):
    executor = CreateAirExportHAWBExecutor(owner, tenant)
    result = executor.execute({
        "mawb_no": "MX-GHOST",
        "hawb_no": "HX-001",
        "consignee_name": "Write Test Customer",
    })

    assert "not found" in result["reply"].lower()


# ── 7. create_sea_import_hbl — happy path ────────────────────────────── #


@pytest.mark.django_db
def test_create_sea_import_hbl_happy_path(owner, tenant, customer, shipper, si_mbl):
    executor = CreateSeaImportHBLExecutor(owner, tenant)
    result = executor.execute({
        "mbl_no": "MBL-W-001",
        "hbl_no": "HBL-W-001",
        "shipper_name": "Write Test Shipper",
        "consignee_name": "Write Test Customer",
    })

    assert "data" in result
    data = result["data"]
    assert data["type"] == "created_entity"
    assert data["entity"] == "SeaImportHBL"
    assert data["hbl_no"] == "HBL-W-001"
    assert data["mbl_no"] == "MBL-W-001"
    assert "HBL-W-001" in result["reply"]


# ── 8. create_sea_import_hbl — MBL not found ─────────────────────────── #


@pytest.mark.django_db
def test_create_sea_import_hbl_mbl_not_found(owner, tenant, customer, shipper):
    executor = CreateSeaImportHBLExecutor(owner, tenant)
    result = executor.execute({
        "mbl_no": "MBL-GHOST",
        "hbl_no": "HBL-001",
        "shipper_name": "Write Test Shipper",
        "consignee_name": "Write Test Customer",
    })

    assert "not found" in result["reply"].lower()


# ── 9. create_sea_export_booking — happy path ────────────────────────── #


@pytest.mark.django_db
def test_create_sea_export_booking_happy_path(
    owner, tenant, customer, shipper, se_pol, se_pod
):
    executor = CreateSeaExportBookingExecutor(owner, tenant)
    result = executor.execute({
        "customer_name": "Write Test Customer",
        "shipper_name": "Write Test Shipper",
        "pol_code": "SGSIN",
        "pod_code": "PKKAR",
        "booking_date": str(date.today()),
    })

    assert "data" in result
    data = result["data"]
    assert data["type"] == "created_entity"
    assert data["entity"] == "SeaExportBooking"
    assert data["booking_no"]
    assert data["job_no"] != "N/A"
    assert "SGSIN" in result["reply"]


# ── 10. create_sea_export_booking — port not found ───────────────────── #


@pytest.mark.django_db
def test_create_sea_export_booking_port_not_found(owner, tenant, customer, shipper):
    executor = CreateSeaExportBookingExecutor(owner, tenant)
    result = executor.execute({
        "customer_name": "Write Test Customer",
        "shipper_name": "Write Test Shipper",
        "pol_code": "XXGHOST",
        "pod_code": "PKKAR",
        "booking_date": str(date.today()),
    })

    assert "not found" in result["reply"].lower()


# ── 11. update_shipment_status — air_import happy path ───────────────── #


@pytest.mark.django_db
def test_update_shipment_status_air_import(owner, tenant, customer, ai_mawb):
    from apps.air_import.models import AirImportHAWB, AirImportHAWBStatus
    from apps.foundation.models import Job, JobModuleType, JobStatus, TradeDirection

    job = Job.objects.create(
        tenant=tenant, job_no="J-AI-S-001",
        module_type=JobModuleType.AIR_IMPORT, status=JobStatus.OPEN,
        direction=TradeDirection.IMPORT, primary_customer=customer,
    )
    hawb = AirImportHAWB.objects.create(
        tenant=tenant,
        mawb=ai_mawb,
        job=job,
        hawb_no="HW-S-001",
        consignee=customer,
        status=AirImportHAWBStatus.CREATED,
    )

    executor = UpdateShipmentStatusExecutor(owner, tenant)
    result = executor.execute({
        "module": "air_import",
        "reference_no": "HW-S-001",
        "new_status": "arrived",
    })

    assert "data" in result
    data = result["data"]
    assert data["type"] == "status_updated"
    assert data["new_status"] == "arrived"
    assert data["old_status"] == "created"
    hawb.refresh_from_db()
    assert hawb.status == "arrived"


# ── 12. update_shipment_status — invalid status ───────────────────────── #


@pytest.mark.django_db
def test_update_shipment_status_invalid_status(owner, tenant):
    executor = UpdateShipmentStatusExecutor(owner, tenant)
    result = executor.execute({
        "module": "air_import",
        "reference_no": "HW-001",
        "new_status": "customs_cleared",
    })

    assert "valid" in result["reply"].lower() or "not valid" in result["reply"].lower()


# ── 13. update_shipment_status — document not found ──────────────────── #


@pytest.mark.django_db
def test_update_shipment_status_not_found(owner, tenant):
    executor = UpdateShipmentStatusExecutor(owner, tenant)
    result = executor.execute({
        "module": "air_import",
        "reference_no": "HW-GHOST",
        "new_status": "arrived",
    })

    assert "not found" in result["reply"].lower()


# ── 14. update_shipment_status — unsupported module ───────────────────── #


@pytest.mark.django_db
def test_update_shipment_status_unsupported_module(owner, tenant):
    executor = UpdateShipmentStatusExecutor(owner, tenant)
    result = executor.execute({
        "module": "sea_export",
        "reference_no": "BK-001",
        "new_status": "completed",
    })

    assert "not supported" in result["reply"].lower() or "supported" in result["reply"].lower()


# ── 15. create_trucking_trip — happy path ────────────────────────────── #


@pytest.mark.django_db
def test_create_trucking_trip_happy_path(
    owner, tenant, customer, trk_job, trk_vehicle, trk_driver
):
    executor = CreateTruckingTripExecutor(owner, tenant)
    result = executor.execute({
        "job_no": "J-TRK-W-001",
        "container_no": "CONT-001",
        "truck_no": "TRK-001",
        "driver_name": "Ahmed Ali",
        "pickup_location": "Port Karachi",
        "delivery_location": "Warehouse A",
    })

    assert "data" in result
    data = result["data"]
    assert data["type"] == "created_entity"
    assert data["entity"] == "TruckingTrip"
    assert data["trip_no"]
    assert data["job_no"] == "J-TRK-W-001"
    assert "trip" in result["reply"].lower()


# ── 16. create_trucking_trip — wrong module ───────────────────────────── #


@pytest.mark.django_db
def test_create_trucking_trip_wrong_module_job(owner, tenant, customer):
    # Provide an AIR_IMPORT job instead of TRUCKING
    Job.objects.create(
        tenant=tenant, job_no="J-AI-NOT-TRK",
        module_type=JobModuleType.AIR_IMPORT, status=JobStatus.OPEN,
        direction=TradeDirection.IMPORT, primary_customer=customer,
    )
    executor = CreateTruckingTripExecutor(owner, tenant)
    result = executor.execute({
        "job_no": "J-AI-NOT-TRK",
        "container_no": "CONT-001",
        "truck_no": "TRK-001",
        "driver_name": "Ahmed Ali",
        "pickup_location": "Port",
        "delivery_location": "Warehouse",
    })

    assert "not found" in result["reply"].lower() or "trucking" in result["reply"].lower()


# ── 17. create_warehouse_inward — happy path ─────────────────────────── #


@pytest.mark.django_db
def test_create_warehouse_inward_happy_path(
    owner, tenant, customer, wh_job, wh_location
):
    executor = CreateWarehouseInwardExecutor(owner, tenant)
    result = executor.execute({
        "job_no": "J-WH-W-001",
        "inward_date": str(date.today()),
        "item_description": "Electronics Components",
        "quantity": 50,
        "location_code": "A-01",
    })

    assert "data" in result
    data = result["data"]
    assert data["type"] == "created_entity"
    assert data["entity"] == "WarehouseInward"
    assert data["inward_no"]
    assert data["job_no"] == "J-WH-W-001"
    assert data["location_code"] == "A-01"
    assert "inward" in result["reply"].lower()


# ── 18. create_warehouse_inward — location not found ─────────────────── #


@pytest.mark.django_db
def test_create_warehouse_inward_location_not_found(owner, tenant, wh_job):
    executor = CreateWarehouseInwardExecutor(owner, tenant)
    result = executor.execute({
        "job_no": "J-WH-W-001",
        "inward_date": str(date.today()),
        "item_description": "Goods",
        "quantity": 10,
        "location_code": "GHOST-99",
    })

    assert "not found" in result["reply"].lower() or "inactive" in result["reply"].lower()


# ── 19. Engine routes write action through Phase 20 executor ──────────── #


@pytest.mark.django_db
def test_engine_routes_create_air_import_hawb_through_executor(
    db, owner, tenant, customer, ai_mawb
):
    from apps.chatbot.models import ChatbotConversation, ChatbotActionLog, ActionLogStatus

    mock = MockAIProvider(
        default=IntentResult(
            action_key="create_air_import_hawb",
            confidence=0.95,
            extracted_payload={
                "mawb_no": "MH-W-001",
                "hawb_no": "HW-ENG-001",
                "consignee_name": "Write Test Customer",
            },
            user_friendly_summary="Creating HAWB.",
            clarification_question=None,
            raw_response="{}",
        )
    )
    conv = ChatbotConversation.objects.create(
        tenant=tenant, user=owner, title="write exec smoke"
    )
    engine = AgentEngine(owner, tenant, provider=mock)

    # First message → creates PENDING CONFIRMATION
    result = engine.process_message(conv, "create hawb HW-ENG-001 under MH-W-001")
    assert result["state"] == MessageState.CONFIRM_REQUIRED

    # Confirm → dispatches via _dispatch_execution → Phase 20 executor
    log = ChatbotActionLog.objects.get(conversation=conv)
    confirm_result = engine.execute_confirmed(log)

    assert confirm_result["status"] == "executed"
    assert "HW-ENG-001" in confirm_result.get("reply", "")


# ── 20. Engine PERMISSION_DENIED for write action ─────────────────────── #


@pytest.mark.django_db
def test_engine_permission_denied_for_write_action(db, tenant):
    """A TENANT_USER without air_import.write gets PERMISSION_DENIED."""
    user = User.objects.create_user(
        email="noperm@write.test",
        username="noperm_write",
        password="pass",
        account_type="TENANT_USER",
        tenant=tenant,
    )
    mock = MockAIProvider(
        default=IntentResult(
            action_key="create_air_import_hawb",
            confidence=0.95,
            extracted_payload={
                "mawb_no": "MH-001",
                "hawb_no": "HW-001",
                "consignee_name": "Test",
            },
            user_friendly_summary="",
            clarification_question=None,
            raw_response="{}",
        )
    )
    conv = ChatbotConversation.objects.create(tenant=tenant, user=user, title="perm write test")
    engine = AgentEngine(user, tenant, provider=mock)
    result = engine.process_message(conv, "create hawb")

    assert result["state"] == MessageState.PERMISSION_DENIED
