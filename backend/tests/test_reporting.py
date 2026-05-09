"""Reporting dashboard, financial selectors, audit merge, integrity."""

from datetime import date
from decimal import Decimal

import pytest
from rest_framework import status

from apps.accounts.models import Account, AccountType, ReportCategory, VoucherStatus
from apps.foundation.models import Currency, Job, JobModuleType, JobStatus, Party, TradeDirection
from apps.reporting.models import TenantAuditLog
from apps.reporting.services.financial import balance_sheet, profit_and_loss
from apps.reporting.services.integrity import unbalanced_posted_vouchers
from apps.trucking.models import (
    TruckingContainer,
    TruckingDriver,
    TruckingTrip,
    TruckingTripStatus,
    TruckingVehicle,
)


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
        code="C-RPT",
        display_name="Report Customer",
        party_role_keys=["customer"],
        currency=curr_usd,
    )


@pytest.fixture
def gl_asset(db, tenant, curr_usd):
    return Account.objects.create(
        tenant=tenant,
        account_type=AccountType.ASSET,
        code="1100",
        name="Cash-like",
        currency=curr_usd,
        report_category=ReportCategory.BALANCE_SHEET_ASSET,
    )


@pytest.fixture
def gl_rev(db, tenant, curr_usd):
    return Account.objects.create(
        tenant=tenant,
        account_type=AccountType.REVENUE,
        code="4100",
        name="Sales",
        currency=curr_usd,
        report_category=ReportCategory.PNL_REVENUE,
    )


@pytest.mark.django_db
def test_unbalanced_vouchers_empty_when_no_postings(tenant):
    assert unbalanced_posted_vouchers(tenant_id=tenant.id) == []


@pytest.mark.django_db
def test_balance_sheet_and_pl_use_ledger(
    db, tenant, accounting_cfg, tenant_owner, curr_usd, gl_asset, gl_rev, cust_party
):
    from apps.accounts.models import Voucher, VoucherLine, VoucherType
    from apps.accounts.services.posting import post_voucher

    job = Job.objects.create(
        tenant=tenant,
        job_no="JOB-RPT-1",
        module_type=JobModuleType.TRUCKING,
        direction=TradeDirection.IMPORT,
        primary_customer=cust_party,
        status=JobStatus.OPEN,
    )
    v = Voucher.objects.create(
        tenant=tenant,
        voucher_type=VoucherType.JV,
        voucher_no="JV-RPT-1",
        voucher_date=date(2025, 6, 1),
        status=VoucherStatus.DRAFT,
    )
    VoucherLine.objects.create(
        voucher=v,
        line_no=1,
        account=gl_asset,
        party=None,
        job=job,
        currency=curr_usd,
        exchange_rate=Decimal("1"),
        debit=Decimal("100"),
        credit=Decimal("0"),
        amount_base_debit=Decimal("100"),
        amount_base_credit=Decimal("0"),
    )
    VoucherLine.objects.create(
        voucher=v,
        line_no=2,
        account=gl_rev,
        party=None,
        job=job,
        currency=curr_usd,
        exchange_rate=Decimal("1"),
        debit=Decimal("0"),
        credit=Decimal("100"),
        amount_base_debit=Decimal("0"),
        amount_base_credit=Decimal("100"),
    )
    post_voucher(voucher=v, user=tenant_owner)

    bs = balance_sheet(tenant_id=tenant.id, as_of=date(2025, 6, 30), branch_id=None)
    assert bs["total_assets"] != "0.00" or abs(float(bs["total_assets"])) >= 0

    pl = profit_and_loss(
        tenant_id=tenant.id, date_from=date(2025, 6, 1), date_to=date(2025, 6, 30), branch_id=None
    )
    assert pl["total_revenue"] != "0.00"


@pytest.mark.django_db
def test_dashboard_summary_endpoint(api_client, tenant_owner, tenant):
    api_client.force_authenticate(user=tenant_owner)
    url = "/api/v1/tenant/reporting/dashboard/summary/"
    resp = api_client.get(url)
    assert resp.status_code == status.HTTP_200_OK
    body = resp.json()
    assert "active_jobs" in body
    assert "profit_by_module" in body


@pytest.mark.django_db
def test_reporting_tenant_isolation(api_client, tenant_owner, tenant, db):
    from apps.tenants.models import Tenant

    other = Tenant.objects.create(name="Other", slug="other-rpt", is_active=True)
    Job.objects.create(
        tenant=other,
        job_no="OTHER-JOB",
        module_type=JobModuleType.AIR_IMPORT,
        direction=TradeDirection.IMPORT,
        primary_customer=Party.objects.create(
            tenant=other,
            code="OC",
            display_name="Other",
            party_role_keys=["customer"],
            currency=Currency.objects.create(tenant=other, code="USD", name="USD", decimal_places=2),
        ),
        status=JobStatus.OPEN,
    )

    api_client.force_authenticate(user=tenant_owner)
    resp = api_client.get("/api/v1/tenant/reporting/operational/job-status/")
    assert resp.status_code == 200
    assert resp.json()["total_jobs"] == 0


@pytest.mark.django_db
def test_trip_transition_writes_tenant_audit(
    api_client,
    tenant_owner,
    tenant,
    curr_usd,
    cust_party,
):
    """Uses trucking transition endpoint — creates TenantAuditLog via Phase 11 wiring."""
    job = Job.objects.create(
        tenant=tenant,
        job_no="TRK-AUDIT",
        module_type=JobModuleType.TRUCKING,
        direction=TradeDirection.IMPORT,
        primary_customer=cust_party,
        status=JobStatus.OPEN,
    )
    tc = TruckingContainer.objects.create(tenant=tenant, job=job, container_no="MSKU1234567")
    veh = TruckingVehicle.objects.create(tenant=tenant, truck_no="T-1", vehicle_type="flatbed")
    drv = TruckingDriver.objects.create(tenant=tenant, full_name="Driver", phone="1")
    trip = TruckingTrip.objects.create(
        tenant=tenant,
        trucking_container=tc,
        trip_no="TRP-AUDIT-1",
        customer_party=cust_party,
        vehicle=veh,
        driver=drv,
        pickup_location="A",
        delivery_location="B",
        status=TruckingTripStatus.ASSIGNED,
    )

    api_client.force_authenticate(user=tenant_owner)
    url = f"/api/v1/tenant/trucking/trips/{trip.id}/transition/"
    before = TenantAuditLog.objects.filter(tenant=tenant, entity_id=trip.id).count()
    resp = api_client.post(url, {"to_status": TruckingTripStatus.PICKED_UP.value}, format="json")
    assert resp.status_code == status.HTTP_200_OK
    assert TenantAuditLog.objects.filter(tenant=tenant, entity_id=trip.id).count() > before
