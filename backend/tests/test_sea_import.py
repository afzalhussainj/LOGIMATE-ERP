"""Sea Import module tests."""

from datetime import date
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework import status

from apps.foundation.models import Currency, Job, JobModuleType, Party, TradeDirection
from apps.sea_import.models import SeaImportBooking, SeaImportMBL, SeaImportPort
from apps.tenants.models import Tenant


@pytest.fixture
def curr_usd(db, tenant):
    return Currency.objects.create(tenant=tenant, code="USD", name="US Dollar", decimal_places=2)


@pytest.fixture
def customer_party(db, tenant, curr_usd):
    return Party.objects.create(
        tenant=tenant,
        code="SI-CUST",
        display_name="Sea Customer",
        party_role_keys=["customer"],
        financial_classification="debtor_local",
        currency=curr_usd,
    )


@pytest.fixture
def shipper_party(db, tenant, curr_usd):
    return Party.objects.create(
        tenant=tenant,
        code="SI-SHIP",
        display_name="Overseas Shipper",
        party_role_keys=["shipper"],
        financial_classification="none",
        currency=curr_usd,
    )


@pytest.fixture
def consignee_party(db, tenant, curr_usd):
    return Party.objects.create(
        tenant=tenant,
        code="SI-CONS",
        display_name="Local Consignee",
        party_role_keys=["consignee"],
        financial_classification="none",
        currency=curr_usd,
    )


@pytest.fixture
def line_party(db, tenant, curr_usd):
    return Party.objects.create(
        tenant=tenant,
        code="SI-LINE",
        display_name="Ocean Carrier",
        party_role_keys=["shipping_line"],
        financial_classification="creditor_foreign",
        currency=curr_usd,
    )


@pytest.fixture
def vendor_party(db, tenant, curr_usd):
    return Party.objects.create(
        tenant=tenant,
        code="SI-VEND",
        display_name="Terminal Vendor",
        party_role_keys=["vendor"],
        financial_classification="creditor_local",
        currency=curr_usd,
    )


@pytest.fixture
def accounting_cfg(db, tenant, curr_usd):
    from apps.accounts.models import AccountingConfig

    return AccountingConfig.objects.create(tenant=tenant, base_currency=curr_usd)


@pytest.fixture
def gl_expense(db, tenant, curr_usd):
    from apps.accounts.models import Account, AccountType, ReportCategory

    return Account.objects.create(
        tenant=tenant,
        account_type=AccountType.EXPENSE,
        code="5201",
        name="Sea import expense",
        currency=curr_usd,
        report_category=ReportCategory.PNL_EXPENSE,
    )


@pytest.fixture
def gl_ap(db, tenant, curr_usd):
    from apps.accounts.models import Account, AccountType, ReportCategory

    return Account.objects.create(
        tenant=tenant,
        account_type=AccountType.LIABILITY,
        code="2105",
        name="AP",
        currency=curr_usd,
        report_category=ReportCategory.BALANCE_SHEET_LIABILITY,
    )


def _create_ports_vessel(api_client, tenant_owner):
    api_client.force_authenticate(user=tenant_owner)
    pol = api_client.post(
        "/api/v1/tenant/sea-import/ports/", {"code": "CNSHA", "name": "Shanghai"}, format="json"
    )
    pod = api_client.post(
        "/api/v1/tenant/sea-import/ports/", {"code": "SGSIN", "name": "Singapore"}, format="json"
    )
    vessel = api_client.post(
        "/api/v1/tenant/sea-import/vessels/", {"name": "MV Pytest"}, format="json"
    )
    assert pol.status_code == status.HTTP_201_CREATED
    assert pod.status_code == status.HTTP_201_CREATED
    assert vessel.status_code == status.HTTP_201_CREATED
    return pol.data["id"], pod.data["id"], vessel.data["id"]


@pytest.mark.django_db
def test_booking_creates_one_job(api_client, tenant_owner, customer_party):
    api_client.force_authenticate(user=tenant_owner)
    r = api_client.post(
        "/api/v1/tenant/sea-import/bookings/",
        {
            "booking_date": str(date.today()),
            "customer": customer_party.id,
            "shipment_details": {"cargo": "FCL"},
        },
        format="json",
    )
    assert r.status_code == status.HTTP_201_CREATED
    job_id = r.data["job"]
    assert Job.objects.filter(pk=job_id, module_type=JobModuleType.SEA_IMPORT).exists()


@pytest.mark.django_db
def test_mbl_hbl_relationship(
    api_client, tenant_owner, customer_party, shipper_party, consignee_party, line_party
):
    api_client.force_authenticate(user=tenant_owner)
    pol_id, pod_id, vessel_id = _create_ports_vessel(api_client, tenant_owner)

    b = api_client.post(
        "/api/v1/tenant/sea-import/bookings/",
        {"booking_date": str(date.today()), "customer": customer_party.id},
        format="json",
    )
    bid = b.data["id"]

    m = api_client.post(
        "/api/v1/tenant/sea-import/mbls/",
        {
            "booking": bid,
            "mbl_no": "MBL-PY-001",
            "shipping_line": line_party.id,
            "pol": pol_id,
            "pod": pod_id,
            "vessel": vessel_id,
            "voyage_no": "V001",
        },
        format="json",
    )
    assert m.status_code == status.HTTP_201_CREATED

    dup_mbl = api_client.post(
        "/api/v1/tenant/sea-import/mbls/",
        {
            "booking": bid,
            "mbl_no": "MBL-PY-DUP",
            "shipping_line": line_party.id,
            "pol": pol_id,
            "pod": pod_id,
        },
        format="json",
    )
    assert dup_mbl.status_code == status.HTTP_400_BAD_REQUEST

    jid = b.data["job"]
    h = api_client.post(
        "/api/v1/tenant/sea-import/hbls/",
        {
            "mbl": m.data["id"],
            "hbl_no": "HBL-PY-001",
            "shipper": shipper_party.id,
            "consignee": consignee_party.id,
        },
        format="json",
    )
    assert h.status_code == status.HTTP_201_CREATED
    assert h.data["job"] == jid


@pytest.mark.django_db
def test_container_lifecycle_strict(
    api_client, tenant_owner, customer_party, shipper_party, consignee_party, line_party
):
    api_client.force_authenticate(user=tenant_owner)
    pol_id, pod_id, _ = _create_ports_vessel(api_client, tenant_owner)
    b = api_client.post(
        "/api/v1/tenant/sea-import/bookings/",
        {"booking_date": str(date.today()), "customer": customer_party.id},
        format="json",
    )
    m = api_client.post(
        "/api/v1/tenant/sea-import/mbls/",
        {
            "booking": b.data["id"],
            "mbl_no": "MBL-PY-002",
            "shipping_line": line_party.id,
            "pol": pol_id,
            "pod": pod_id,
        },
        format="json",
    )
    h = api_client.post(
        "/api/v1/tenant/sea-import/hbls/",
        {
            "mbl": m.data["id"],
            "hbl_no": "HBL-PY-002",
            "shipper": shipper_party.id,
            "consignee": consignee_party.id,
        },
        format="json",
    )
    c = api_client.post(
        "/api/v1/tenant/sea-import/containers/",
        {"hbl": h.data["id"], "container_no": "CONT-PY-01", "size_ft": 20},
        format="json",
    )
    assert c.status_code == status.HTTP_201_CREATED
    cid = c.data["id"]

    skip = api_client.post(
        f"/api/v1/tenant/sea-import/containers/{cid}/transition/",
        {"status": "arrived"},
        format="json",
    )
    assert skip.status_code == status.HTTP_400_BAD_REQUEST

    for st in ["loaded_shipper", "loaded_vessel", "arrived"]:
        ok = api_client.post(
            f"/api/v1/tenant/sea-import/containers/{cid}/transition/", {"status": st}, format="json"
        )
        assert ok.status_code == status.HTTP_200_OK


@pytest.mark.django_db
def test_demurrage_calculate(
    api_client, tenant_owner, customer_party, shipper_party, consignee_party, line_party
):
    api_client.force_authenticate(user=tenant_owner)
    pol_id, pod_id, _ = _create_ports_vessel(api_client, tenant_owner)
    b = api_client.post(
        "/api/v1/tenant/sea-import/bookings/",
        {"booking_date": str(date.today()), "customer": customer_party.id},
        format="json",
    )
    dmbl = api_client.post(
        "/api/v1/tenant/sea-import/mbls/",
        {
            "booking": b.data["id"],
            "mbl_no": "MBL-PY-003",
            "shipping_line": line_party.id,
            "pol": pol_id,
            "pod": pod_id,
        },
        format="json",
    )
    assert dmbl.status_code == status.HTTP_201_CREATED
    jid = b.data["job"]

    row = api_client.post(
        "/api/v1/tenant/sea-import/demurrage/",
        {
            "kind": "demurrage",
            "job": jid,
            "free_days": 3,
            "period_start": "2026-01-01",
            "period_end": "2026-01-10",
            "daily_rate": "100.0000",
        },
        format="json",
    )
    assert row.status_code == status.HTTP_201_CREATED

    calc = api_client.post(
        f"/api/v1/tenant/sea-import/demurrage/{row.data['id']}/calculate/", {}, format="json"
    )
    assert calc.status_code == status.HTTP_200_OK
    assert calc.data["billable_days"] == 7
    assert Decimal(calc.data["calculated_amount"]) == Decimal("700.00")


@pytest.mark.django_db
def test_delivery_order_requires_arrival(
    api_client, tenant_owner, customer_party, shipper_party, consignee_party, line_party
):
    api_client.force_authenticate(user=tenant_owner)
    pol_id, pod_id, _ = _create_ports_vessel(api_client, tenant_owner)
    b = api_client.post(
        "/api/v1/tenant/sea-import/bookings/",
        {"booking_date": str(date.today()), "customer": customer_party.id},
        format="json",
    )
    m = api_client.post(
        "/api/v1/tenant/sea-import/mbls/",
        {
            "booking": b.data["id"],
            "mbl_no": "MBL-PY-004",
            "shipping_line": line_party.id,
            "pol": pol_id,
            "pod": pod_id,
        },
        format="json",
    )
    h = api_client.post(
        "/api/v1/tenant/sea-import/hbls/",
        {
            "mbl": m.data["id"],
            "hbl_no": "HBL-PY-004",
            "shipper": shipper_party.id,
            "consignee": consignee_party.id,
        },
        format="json",
    )
    hid = h.data["id"]

    api_client.post(
        "/api/v1/tenant/sea-import/containers/",
        {"hbl": hid, "container_no": "CONT-PY-DO", "size_ft": 40},
        format="json",
    )

    bad = api_client.post("/api/v1/tenant/sea-import/delivery-orders/", {"hbl": hid}, format="json")
    assert bad.status_code == status.HTTP_400_BAD_REQUEST

    api_client.patch(
        f"/api/v1/tenant/sea-import/hbls/{hid}/",
        {"arrival_acknowledged_at": timezone.now().isoformat()},
        format="json",
    )

    good = api_client.post(
        "/api/v1/tenant/sea-import/delivery-orders/", {"hbl": hid}, format="json"
    )
    assert good.status_code == status.HTTP_201_CREATED

    pr = api_client.get(f"/api/v1/tenant/sea-import/delivery-orders/{good.data['id']}/print_html/")
    assert pr.status_code == status.HTTP_200_OK
    assert "html" in pr.data


@pytest.mark.django_db
def test_expense_profitability_by_sea_hbl(
    api_client,
    tenant_owner,
    accounting_cfg,
    customer_party,
    shipper_party,
    consignee_party,
    line_party,
    vendor_party,
    curr_usd,
    gl_expense,
    gl_ap,
):
    api_client.force_authenticate(user=tenant_owner)
    pol_id, pod_id, _ = _create_ports_vessel(api_client, tenant_owner)
    b = api_client.post(
        "/api/v1/tenant/sea-import/bookings/",
        {"booking_date": str(date.today()), "customer": customer_party.id},
        format="json",
    )
    m = api_client.post(
        "/api/v1/tenant/sea-import/mbls/",
        {
            "booking": b.data["id"],
            "mbl_no": "MBL-PY-PNL",
            "shipping_line": line_party.id,
            "pol": pol_id,
            "pod": pod_id,
        },
        format="json",
    )
    h = api_client.post(
        "/api/v1/tenant/sea-import/hbls/",
        {
            "mbl": m.data["id"],
            "hbl_no": "HBL-PY-PNL",
            "shipper": shipper_party.id,
            "consignee": consignee_party.id,
        },
        format="json",
    )
    jid = b.data["job"]
    hid = h.data["id"]

    ex = api_client.post(
        "/api/v1/tenant/opfinance/expenses/",
        {
            "job": jid,
            "module_type": JobModuleType.SEA_IMPORT,
            "vendor_party": vendor_party.id,
            "document_date": str(date.today()),
            "currency": curr_usd.id,
            "exchange_rate": "1",
            "payable_account": gl_ap.id,
            "sea_import_hbl": hid,
            "lines": [{"expense_account": gl_expense.id, "amount": "55.00"}],
        },
        format="json",
    )
    assert ex.status_code == status.HTTP_201_CREATED
    api_client.post(f"/api/v1/tenant/opfinance/expenses/{ex.data['id']}/post/")
    pr = api_client.get(
        "/api/v1/tenant/opfinance/profitability/",
        {"job": jid, "sea_import_hbl": hid},
    )
    assert pr.status_code == status.HTTP_200_OK
    assert Decimal(pr.data["total_expense"]) == Decimal("55.00")


@pytest.mark.django_db
def test_tenant_isolation_mbl(api_client, tenant_owner, customer_party):
    other = Tenant.objects.create(name="Other SI", slug="other-si")
    curr = Currency.objects.create(tenant=other, code="USD", name="US Dollar", decimal_places=2)
    cust = Party.objects.create(
        tenant=other,
        code="O",
        display_name="Other",
        party_role_keys=["customer"],
        financial_classification="debtor_local",
        currency=curr,
    )
    job = Job.objects.create(
        tenant=other,
        job_no="OSIJ",
        module_type=JobModuleType.SEA_IMPORT,
        direction=TradeDirection.IMPORT,
        primary_customer=cust,
    )
    booking = SeaImportBooking.objects.create(
        tenant=other,
        booking_no="BK-OTHER",
        booking_date=date.today(),
        customer=cust,
        job=job,
    )
    pol_pod = SeaImportPort.objects.create(tenant=other, code="XX", name="Port X")
    line = Party.objects.create(
        tenant=other,
        code="L",
        display_name="Line",
        party_role_keys=["shipping_line"],
        financial_classification="creditor_foreign",
        currency=curr,
    )
    foreign_mbl = SeaImportMBL.objects.create(
        tenant=other,
        booking=booking,
        mbl_no="MBL-OTHER",
        shipping_line=line,
        pol=pol_pod,
        pod=pol_pod,
    )

    api_client.force_authenticate(user=tenant_owner)
    res = api_client.get(f"/api/v1/tenant/sea-import/mbls/{foreign_mbl.id}/")
    assert res.status_code == status.HTTP_404_NOT_FOUND
