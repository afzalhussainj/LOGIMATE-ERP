"""Trucking trips, status lifecycle, opfinance integration, profitability."""

from datetime import date
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from rest_framework import status

from apps.accounts.models import Account, AccountType, LedgerEntry, ReportCategory
from apps.foundation.models import Currency, Job, JobModuleType, JobStatus, Party, TradeDirection
from apps.opfinance.models import Expense, Invoice, OperationalDocStatus
from apps.trucking.models import TruckingContainer, TruckingDriver, TruckingTrip, TruckingTripStatus, TruckingVehicle
from apps.trucking.services.status import validate_transition


@pytest.fixture
def curr_usd(db, tenant):
    return Currency.objects.create(tenant=tenant, code="USD", name="US Dollar", decimal_places=2)


@pytest.fixture
def accounting_cfg(db, tenant, curr_usd):
    from apps.accounts.models import AccountingConfig

    return AccountingConfig.objects.create(tenant=tenant, base_currency=curr_usd)


@pytest.fixture
def cust_party(db, tenant, curr_usd):
    return Party.objects.create(
        tenant=tenant,
        code="C-TRK",
        display_name="Trucking Customer",
        party_role_keys=["customer"],
        financial_classification="debtor_local",
        currency=curr_usd,
    )


@pytest.fixture
def vend_party(db, tenant, curr_usd):
    return Party.objects.create(
        tenant=tenant,
        code="V-TRK",
        display_name="Fuel Vendor",
        party_role_keys=["vendor"],
        financial_classification="creditor_local",
        currency=curr_usd,
    )


@pytest.fixture
def gl_expense(db, tenant, curr_usd):
    return Account.objects.create(
        tenant=tenant,
        account_type=AccountType.EXPENSE,
        code="5100",
        name="Trucking expense",
        currency=curr_usd,
        report_category=ReportCategory.PNL_EXPENSE,
    )


@pytest.fixture
def gl_ap(db, tenant, curr_usd):
    return Account.objects.create(
        tenant=tenant,
        account_type=AccountType.LIABILITY,
        code="2100",
        name="AP",
        currency=curr_usd,
        report_category=ReportCategory.BALANCE_SHEET_LIABILITY,
    )


@pytest.fixture
def gl_revenue(db, tenant, curr_usd):
    return Account.objects.create(
        tenant=tenant,
        account_type=AccountType.REVENUE,
        code="4100",
        name="Trucking revenue",
        currency=curr_usd,
        report_category=ReportCategory.PNL_REVENUE,
    )


@pytest.fixture
def gl_ar(db, tenant, curr_usd):
    return Account.objects.create(
        tenant=tenant,
        account_type=AccountType.ASSET,
        code="1100",
        name="AR",
        currency=curr_usd,
        report_category=ReportCategory.BALANCE_SHEET_ASSET,
    )


@pytest.fixture
def trucking_job(db, tenant, cust_party):
    return Job.objects.create(
        tenant=tenant,
        job_no="TRK-JOB-1",
        module_type=JobModuleType.TRUCKING,
        direction=TradeDirection.IMPORT,
        primary_customer=cust_party,
        status=JobStatus.OPEN,
        origin="",
        destination="",
    )


@pytest.fixture
def vehicle(db, tenant):
    return TruckingVehicle.objects.create(tenant=tenant, truck_no="ABC-1001", vehicle_type="flatbed")


@pytest.fixture
def driver(db, tenant):
    return TruckingDriver.objects.create(tenant=tenant, full_name="Alex Driver", phone="+100")


@pytest.fixture
def container_row(db, tenant, trucking_job):
    return TruckingContainer.objects.create(tenant=tenant, job=trucking_job, container_no="MSKU1234567")


@pytest.mark.django_db
def test_trip_requires_container_and_job(api_client, tenant_owner, trucking_job, cust_party, vehicle, driver, container_row):
    api_client.force_authenticate(user=tenant_owner)

    r = api_client.post(
        "/api/v1/tenant/trucking/trips/",
        {
            "trucking_container": container_row.id,
            "customer_party": cust_party.id,
            "vehicle": vehicle.id,
            "driver": driver.id,
            "pickup_location": "Yard A",
            "delivery_location": "Warehouse B",
            "planned_dispatch_at": "2026-06-01T08:00:00Z",
            "planned_delivery_at": "2026-06-01T18:00:00Z",
        },
        format="json",
    )
    assert r.status_code == status.HTTP_201_CREATED
    assert r.data["job"] == trucking_job.id
    assert r.data["container_no"] == "MSKU1234567"


@pytest.mark.django_db
def test_multiple_trips_per_job_and_container(api_client, tenant_owner, trucking_job, cust_party, vehicle, driver, container_row):
    api_client.force_authenticate(user=tenant_owner)

    def create_trip():
        return api_client.post(
            "/api/v1/tenant/trucking/trips/",
            {
                "trucking_container": container_row.id,
                "customer_party": cust_party.id,
                "vehicle": vehicle.id,
                "driver": driver.id,
                "pickup_location": "A",
                "delivery_location": "B",
            },
            format="json",
        )

    a = create_trip()
    b = create_trip()
    assert a.status_code == status.HTTP_201_CREATED and b.status_code == status.HTTP_201_CREATED
    assert a.data["trucking_container"] == b.data["trucking_container"]


@pytest.mark.django_db
def test_status_lifecycle_and_invalid_skip(api_client, tenant_owner, trucking_job, cust_party, vehicle, driver, container_row):
    api_client.force_authenticate(user=tenant_owner)
    r = api_client.post(
        "/api/v1/tenant/trucking/trips/",
        {
            "trucking_container": container_row.id,
            "customer_party": cust_party.id,
            "vehicle": vehicle.id,
            "driver": driver.id,
            "pickup_location": "A",
            "delivery_location": "B",
        },
        format="json",
    )
    tid = r.data["id"]
    bad = api_client.post(f"/api/v1/tenant/trucking/trips/{tid}/transition/", {"to_status": "delivered"}, format="json")
    assert bad.status_code == status.HTTP_400_BAD_REQUEST

    for st in (
        TruckingTripStatus.PICKED_UP,
        TruckingTripStatus.IN_TRANSIT,
        TruckingTripStatus.DELIVERED,
        TruckingTripStatus.COMPLETED,
    ):
        ok = api_client.post(f"/api/v1/tenant/trucking/trips/{tid}/transition/", {"to_status": st}, format="json")
        assert ok.status_code == status.HTTP_200_OK, ok.data

    trip = TruckingTrip.objects.get(pk=tid)
    assert trip.status == TruckingTripStatus.COMPLETED
    assert trip.status_history.count() == 4


@pytest.mark.django_db
def test_validate_transition_helper(container_row, tenant, trucking_job, cust_party, vehicle, driver):
    trip = TruckingTrip.objects.create(
        tenant=tenant,
        trucking_container=container_row,
        trip_no="TRP-X",
        customer_party=cust_party,
        vehicle=vehicle,
        driver=driver,
        pickup_location="a",
        delivery_location="b",
        status=TruckingTripStatus.ASSIGNED,
    )
    with pytest.raises(ValidationError):
        validate_transition(trip=trip, new_status=TruckingTripStatus.IN_TRANSIT)


@pytest.mark.django_db
def test_planned_actual_fields(api_client, tenant_owner, trucking_job, cust_party, vehicle, driver, container_row):
    api_client.force_authenticate(user=tenant_owner)
    r = api_client.post(
        "/api/v1/tenant/trucking/trips/",
        {
            "trucking_container": container_row.id,
            "customer_party": cust_party.id,
            "vehicle": vehicle.id,
            "driver": driver.id,
            "pickup_location": "A",
            "delivery_location": "B",
            "planned_dispatch_at": "2026-07-01T06:00:00Z",
            "planned_delivery_at": "2026-07-01T20:00:00Z",
            "actual_dispatch_at": "2026-07-01T07:30:00Z",
            "actual_delivery_at": "2026-07-01T21:00:00Z",
        },
        format="json",
    )
    assert r.status_code == status.HTTP_201_CREATED
    assert r.data["actual_dispatch_at"] is not None


@pytest.mark.django_db
def test_trucking_expense_affects_profitability(
    api_client,
    tenant_owner,
    accounting_cfg,
    trucking_job,
    cust_party,
    vend_party,
    curr_usd,
    gl_expense,
    gl_ap,
    gl_revenue,
    gl_ar,
    vehicle,
    driver,
    container_row,
):
    api_client.force_authenticate(user=tenant_owner)

    trip_res = api_client.post(
        "/api/v1/tenant/trucking/trips/",
        {
            "trucking_container": container_row.id,
            "customer_party": cust_party.id,
            "vehicle": vehicle.id,
            "driver": driver.id,
            "pickup_location": "A",
            "delivery_location": "B",
        },
        format="json",
    )
    trip_id = trip_res.data["id"]

    inv_res = api_client.post(
        "/api/v1/tenant/opfinance/invoices/",
        {
            "job": trucking_job.id,
            "module_type": JobModuleType.TRUCKING,
            "customer_party": cust_party.id,
            "document_date": str(date.today()),
            "invoice_kind": "local",
            "consolidation_role": "standalone",
            "currency": curr_usd.id,
            "exchange_rate": "1",
            "receivable_account": gl_ar.id,
            "trucking_trip": trip_id,
            "lines": [{"revenue_account": gl_revenue.id, "description": "Line", "amount": "500.00"}],
        },
        format="json",
    )
    assert inv_res.status_code == status.HTTP_201_CREATED
    api_client.post(f"/api/v1/tenant/opfinance/invoices/{inv_res.data['id']}/post/")

    ex_res = api_client.post(
        "/api/v1/tenant/opfinance/expenses/",
        {
            "job": trucking_job.id,
            "module_type": JobModuleType.TRUCKING,
            "vendor_party": vend_party.id,
            "document_date": str(date.today()),
            "vendor_invoice_ref": "FUEL-TRK-1",
            "currency": curr_usd.id,
            "exchange_rate": "1",
            "payable_account": gl_ap.id,
            "trucking_trip": trip_id,
            "lines": [
                {
                    "expense_account": gl_expense.id,
                    "amount": "100.00",
                    "trucking_expense_category": "fuel",
                }
            ],
        },
        format="json",
    )
    assert ex_res.status_code == status.HTTP_201_CREATED
    api_client.post(f"/api/v1/tenant/opfinance/expenses/{ex_res.data['id']}/post/")

    pr = api_client.get("/api/v1/tenant/opfinance/profitability/", {"job": trucking_job.id})
    assert pr.status_code == status.HTTP_200_OK
    assert Decimal(pr.data["total_revenue"]) >= Decimal("500")
    assert Decimal(pr.data["total_expense"]) >= Decimal("100")


@pytest.fixture
def tenant_b_iso(db):
    from apps.tenants.models import Tenant

    return Tenant.objects.create(name="Iso Tenant", slug="iso-trucking", is_active=True, contact_email="i@t.com")


@pytest.fixture
def tenant_b_owner_iso(db, tenant_b_iso):
    from apps.members.models import User

    return User.objects.create_user(
        email="iso-owner@trucking.com",
        username="iso_owner_trk",
        password="pass12345",
        account_type="TENANT_OWNER",
        tenant=tenant_b_iso,
        first_name="Iso",
        last_name="Owner",
    )


@pytest.mark.django_db
def test_tenant_isolation_trips(api_client, tenant_owner, tenant_b_owner_iso, trucking_job, cust_party, vehicle, driver, container_row):
    api_client.force_authenticate(user=tenant_owner)
    created = api_client.post(
        "/api/v1/tenant/trucking/trips/",
        {
            "trucking_container": container_row.id,
            "customer_party": cust_party.id,
            "vehicle": vehicle.id,
            "driver": driver.id,
            "pickup_location": "A",
            "delivery_location": "B",
        },
        format="json",
    )
    assert created.status_code == status.HTTP_201_CREATED
    tid = created.data["id"]

    api_client.force_authenticate(user=tenant_b_owner_iso)
    res = api_client.get("/api/v1/tenant/trucking/trips/")
    assert res.status_code == status.HTTP_200_OK
    rows = res.data.get("results") if isinstance(res.data, dict) else res.data
    ids = [x["id"] for x in rows or []]
    assert tid not in ids
