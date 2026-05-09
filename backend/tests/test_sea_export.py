"""Sea Export module tests."""

from datetime import date
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework import status

from apps.foundation.models import Currency, Job, JobModuleType, Party, TradeDirection
from apps.sea_export.services.status import BOOKING_STATUS_FLOW


@pytest.fixture
def curr_usd(db, tenant):
    return Currency.objects.create(tenant=tenant, code="USD", name="US Dollar", decimal_places=2)


@pytest.fixture
def customer_party(db, tenant, curr_usd):
    return Party.objects.create(
        tenant=tenant,
        code="SX-CUST",
        display_name="Sea Export Customer",
        party_role_keys=["customer"],
        financial_classification="debtor_local",
        currency=curr_usd,
    )


@pytest.fixture
def shipper_party(db, tenant, curr_usd):
    return Party.objects.create(
        tenant=tenant,
        code="SX-SHIP",
        display_name="Exporter Shipper",
        party_role_keys=["shipper"],
        financial_classification="none",
        currency=curr_usd,
    )


@pytest.fixture
def consignee_party(db, tenant, curr_usd):
    return Party.objects.create(
        tenant=tenant,
        code="SX-CONS",
        display_name="Overseas Consignee",
        party_role_keys=["consignee"],
        financial_classification="none",
        currency=curr_usd,
    )


@pytest.fixture
def line_party(db, tenant, curr_usd):
    return Party.objects.create(
        tenant=tenant,
        code="SX-LINE",
        display_name="Ocean Carrier",
        party_role_keys=["shipping_line"],
        financial_classification="creditor_foreign",
        currency=curr_usd,
    )


@pytest.fixture
def vendor_party(db, tenant, curr_usd):
    return Party.objects.create(
        tenant=tenant,
        code="SX-VEND",
        display_name="Vendor",
        party_role_keys=["vendor"],
        financial_classification="creditor_local",
        currency=curr_usd,
    )


@pytest.fixture
def gl_expense(db, tenant, curr_usd):
    from apps.accounts.models import Account, AccountType, ReportCategory

    return Account.objects.create(
        tenant=tenant,
        account_type=AccountType.EXPENSE,
        code="5301",
        name="Sea export expense",
        currency=curr_usd,
        report_category=ReportCategory.PNL_EXPENSE,
    )


@pytest.fixture
def gl_ap(db, tenant, curr_usd):
    from apps.accounts.models import Account, AccountType, ReportCategory

    return Account.objects.create(
        tenant=tenant,
        account_type=AccountType.LIABILITY,
        code="2107",
        name="AP",
        currency=curr_usd,
        report_category=ReportCategory.BALANCE_SHEET_LIABILITY,
    )


@pytest.fixture
def gl_revenue(db, tenant, curr_usd):
    from apps.accounts.models import Account, AccountType, ReportCategory

    return Account.objects.create(
        tenant=tenant,
        account_type=AccountType.REVENUE,
        code="4107",
        name="Sea freight revenue",
        currency=curr_usd,
        report_category=ReportCategory.PNL_REVENUE,
    )


@pytest.fixture
def gl_ar(db, tenant, curr_usd):
    from apps.accounts.models import Account, AccountType, ReportCategory

    return Account.objects.create(
        tenant=tenant,
        account_type=AccountType.ASSET,
        code="1207",
        name="AR",
        currency=curr_usd,
        report_category=ReportCategory.BALANCE_SHEET_ASSET,
    )


def _ports_and_booking(api_client, tenant_owner, customer_party, shipper_party):
    api_client.force_authenticate(user=tenant_owner)
    pol = api_client.post("/api/v1/tenant/sea-export/ports/", {"code": "CNSHA", "name": "Shanghai"}, format="json")
    pod = api_client.post("/api/v1/tenant/sea-export/ports/", {"code": "USLAX", "name": "Los Angeles"}, format="json")
    assert pol.status_code == status.HTTP_201_CREATED
    assert pod.status_code == status.HTTP_201_CREATED
    b = api_client.post(
        "/api/v1/tenant/sea-export/bookings/",
        {
            "booking_date": str(date.today()),
            "customer": customer_party.id,
            "shipper": shipper_party.id,
            "pol": pol.data["id"],
            "pod": pod.data["id"],
        },
        format="json",
    )
    assert b.status_code == status.HTTP_201_CREATED
    return pol.data["id"], pod.data["id"], b.data["id"], b.data["job"]


@pytest.mark.django_db
def test_booking_before_mbl_and_manual_mbl(api_client, tenant_owner, customer_party, shipper_party, line_party):
    api_client.force_authenticate(user=tenant_owner)
    _, _, bid, jid = _ports_and_booking(api_client, tenant_owner, customer_party, shipper_party)

    bad = api_client.post(
        "/api/v1/tenant/sea-export/mbls/",
        {"job": jid, "booking": bid, "mbl_no": "   ", "shipping_line": line_party.id},
        format="json",
    )
    assert bad.status_code == status.HTTP_400_BAD_REQUEST

    wrong_job = Job.objects.create(
        tenant_id=tenant_owner.tenant_id,
        job_no="SX-OTHER-JOB",
        module_type=JobModuleType.SEA_EXPORT,
        direction=TradeDirection.EXPORT,
        primary_customer=customer_party,
    )

    bad_job = api_client.post(
        "/api/v1/tenant/sea-export/mbls/",
        {"job": wrong_job.id, "booking": bid, "mbl_no": "OOLU123", "shipping_line": line_party.id},
        format="json",
    )
    assert bad_job.status_code == status.HTTP_400_BAD_REQUEST

    ok = api_client.post(
        "/api/v1/tenant/sea-export/mbls/",
        {"job": jid, "booking": bid, "mbl_no": "OOLU1234567", "shipping_line": line_party.id},
        format="json",
    )
    assert ok.status_code == status.HTTP_201_CREATED


@pytest.mark.django_db
def test_hbl_container_and_cbm(api_client, tenant_owner, customer_party, shipper_party, consignee_party, line_party):
    api_client.force_authenticate(user=tenant_owner)
    _, _, bid, jid = _ports_and_booking(api_client, tenant_owner, customer_party, shipper_party)
    m = api_client.post(
        "/api/v1/tenant/sea-export/mbls/",
        {"job": jid, "booking": bid, "mbl_no": "TEST-MBL-001", "shipping_line": line_party.id},
        format="json",
    )
    assert m.status_code == status.HTTP_201_CREATED

    bad_cbm = api_client.post(
        "/api/v1/tenant/sea-export/hbls/",
        {
            "mbl": m.data["id"],
            "hbl_no": "HBL-BAD",
            "shipper": shipper_party.id,
            "consignee": consignee_party.id,
            "cbm": "-1",
        },
        format="json",
    )
    assert bad_cbm.status_code == status.HTTP_400_BAD_REQUEST

    h = api_client.post(
        "/api/v1/tenant/sea-export/hbls/",
        {
            "mbl": m.data["id"],
            "hbl_no": "HBL-OK-1",
            "shipper": shipper_party.id,
            "consignee": consignee_party.id,
            "cbm": "12.5",
        },
        format="json",
    )
    assert h.status_code == status.HTTP_201_CREATED

    c = api_client.post(
        "/api/v1/tenant/sea-export/containers/",
        {
            "hbl": h.data["id"],
            "container_no": "MSKU1234567",
            "size_ft": 40,
            "equipment_type": "HC",
        },
        format="json",
    )
    assert c.status_code == status.HTTP_201_CREATED
    assert c.data["job"] == h.data["job"]


@pytest.mark.django_db
def test_booking_status_flow(api_client, tenant_owner, customer_party, shipper_party):
    api_client.force_authenticate(user=tenant_owner)
    _, _, bid, _ = _ports_and_booking(api_client, tenant_owner, customer_party, shipper_party)

    for st in BOOKING_STATUS_FLOW[1:]:
        r = api_client.post(f"/api/v1/tenant/sea-export/bookings/{bid}/transition/", {"status": st}, format="json")
        assert r.status_code == status.HTTP_200_OK
        assert r.data["status"] == st


@pytest.mark.django_db
def test_container_status_flow(api_client, tenant_owner, customer_party, shipper_party, consignee_party, line_party):
    from apps.sea_export.models import CONTAINER_STATUS_ORDER

    api_client.force_authenticate(user=tenant_owner)
    _, _, bid, jid = _ports_and_booking(api_client, tenant_owner, customer_party, shipper_party)
    m = api_client.post(
        "/api/v1/tenant/sea-export/mbls/",
        {"job": jid, "booking": bid, "mbl_no": "FLOW-MBL", "shipping_line": line_party.id},
        format="json",
    )
    h = api_client.post(
        "/api/v1/tenant/sea-export/hbls/",
        {
            "mbl": m.data["id"],
            "hbl_no": "FLOW-HBL",
            "shipper": shipper_party.id,
            "consignee": consignee_party.id,
            "cbm": "10",
        },
        format="json",
    )
    c = api_client.post(
        "/api/v1/tenant/sea-export/containers/",
        {"hbl": h.data["id"], "container_no": "FCIU7654321", "size_ft": 20},
        format="json",
    )
    cid = c.data["id"]
    for st in CONTAINER_STATUS_ORDER[1:]:
        r = api_client.post(f"/api/v1/tenant/sea-export/containers/{cid}/transition/", {"status": st}, format="json")
        assert r.status_code == status.HTTP_200_OK


@pytest.mark.django_db
def test_load_plan_allocation_cap(api_client, tenant_owner, customer_party, shipper_party, consignee_party, line_party):
    api_client.force_authenticate(user=tenant_owner)
    _, _, bid, jid = _ports_and_booking(api_client, tenant_owner, customer_party, shipper_party)
    vessel = api_client.post("/api/v1/tenant/sea-export/vessels/", {"name": "MV Test"}, format="json")
    assert vessel.status_code == status.HTTP_201_CREATED
    m = api_client.post(
        "/api/v1/tenant/sea-export/mbls/",
        {"job": jid, "booking": bid, "mbl_no": "LP-MBL", "shipping_line": line_party.id, "vessel": vessel.data["id"]},
        format="json",
    )
    h = api_client.post(
        "/api/v1/tenant/sea-export/hbls/",
        {
            "mbl": m.data["id"],
            "hbl_no": "LP-HBL",
            "shipper": shipper_party.id,
            "consignee": consignee_party.id,
            "cbm": "5",
        },
        format="json",
    )
    c = api_client.post(
        "/api/v1/tenant/sea-export/containers/",
        {"hbl": h.data["id"], "container_no": "TEMU9999999", "size_ft": 40},
        format="json",
    )
    lp = api_client.post(
        "/api/v1/tenant/sea-export/load-plans/",
        {
            "vessel": vessel.data["id"],
            "voyage_no": "V99",
            "sailing_date": str(date.today()),
            "mbl": m.data["id"],
        },
        format="json",
    )
    assert lp.status_code == status.HTTP_201_CREATED
    bad_line = api_client.post(
        "/api/v1/tenant/sea-export/load-plan-lines/",
        {
            "load_plan": lp.data["id"],
            "container": c.data["id"],
            "booking": bid,
            "hbl": h.data["id"],
            "allocated_cbm": "6",
        },
        format="json",
    )
    assert bad_line.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_expense_vendor_invoice_ref_unique_and_required(
    api_client, tenant_owner, customer_party, shipper_party, consignee_party, line_party, vendor_party, curr_usd, gl_expense, gl_ap
):
    api_client.force_authenticate(user=tenant_owner)
    _, _, bid, jid = _ports_and_booking(api_client, tenant_owner, customer_party, shipper_party)
    m = api_client.post(
        "/api/v1/tenant/sea-export/mbls/",
        {"job": jid, "booking": bid, "mbl_no": "EXP-MBL", "shipping_line": line_party.id},
        format="json",
    )
    h = api_client.post(
        "/api/v1/tenant/sea-export/hbls/",
        {
            "mbl": m.data["id"],
            "hbl_no": "EXP-HBL",
            "shipper": shipper_party.id,
            "consignee": consignee_party.id,
            "cbm": "3",
        },
        format="json",
    )
    hjid = h.data["job"]

    missing_ref = api_client.post(
        "/api/v1/tenant/opfinance/expenses/",
        {
            "job": hjid,
            "module_type": "sea_export",
            "vendor_party": vendor_party.id,
            "document_date": str(date.today()),
            "vendor_invoice_ref": "",
            "currency": curr_usd.id,
            "exchange_rate": "1",
            "payable_account": gl_ap.id,
            "sea_export_hbl": h.data["id"],
            "lines": [{"expense_account": gl_expense.id, "description": "THC", "amount": "50.00"}],
        },
        format="json",
    )
    assert missing_ref.status_code == status.HTTP_400_BAD_REQUEST

    ok1 = api_client.post(
        "/api/v1/tenant/opfinance/expenses/",
        {
            "job": hjid,
            "module_type": "sea_export",
            "vendor_party": vendor_party.id,
            "document_date": str(date.today()),
            "vendor_invoice_ref": "INV-SX-001",
            "currency": curr_usd.id,
            "exchange_rate": "1",
            "payable_account": gl_ap.id,
            "sea_export_hbl": h.data["id"],
            "lines": [{"expense_account": gl_expense.id, "description": "THC", "amount": "50.00"}],
        },
        format="json",
    )
    assert ok1.status_code == status.HTTP_201_CREATED

    dup = api_client.post(
        "/api/v1/tenant/opfinance/expenses/",
        {
            "job": hjid,
            "module_type": "sea_export",
            "vendor_party": vendor_party.id,
            "document_date": str(date.today()),
            "vendor_invoice_ref": "INV-SX-001",
            "currency": curr_usd.id,
            "exchange_rate": "1",
            "payable_account": gl_ap.id,
            "sea_export_hbl": h.data["id"],
            "lines": [{"expense_account": gl_expense.id, "description": "Other", "amount": "10.00"}],
        },
        format="json",
    )
    assert dup.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_master_invoice(api_client, tenant_owner, customer_party, shipper_party, consignee_party, line_party, curr_usd, gl_revenue, gl_ar):
    api_client.force_authenticate(user=tenant_owner)
    _, _, bid, jid = _ports_and_booking(api_client, tenant_owner, customer_party, shipper_party)
    m = api_client.post(
        "/api/v1/tenant/sea-export/mbls/",
        {"job": jid, "booking": bid, "mbl_no": "MASTER-MBL", "shipping_line": line_party.id},
        format="json",
    )
    h1 = api_client.post(
        "/api/v1/tenant/sea-export/hbls/",
        {
            "mbl": m.data["id"],
            "hbl_no": "M-H1",
            "shipper": shipper_party.id,
            "consignee": consignee_party.id,
            "cbm": "4",
        },
        format="json",
    )
    h2 = api_client.post(
        "/api/v1/tenant/sea-export/hbls/",
        {
            "mbl": m.data["id"],
            "hbl_no": "M-H2",
            "shipper": shipper_party.id,
            "consignee": consignee_party.id,
            "cbm": "6",
        },
        format="json",
    )
    res = api_client.post(
        f"/api/v1/tenant/sea-export/mbls/{m.data['id']}/create_master_invoice/",
        {
            "customer_party": customer_party.id,
            "currency": curr_usd.id,
            "exchange_rate": "1",
            "receivable_account": gl_ar.id,
            "document_date": str(date.today()),
            "invoice_kind": "local",
            "lines": [
                {"hbl_id": h1.data["id"], "revenue_account": gl_revenue.id, "amount": "100.00"},
                {"hbl_id": h2.data["id"], "revenue_account": gl_revenue.id, "amount": "200.00"},
            ],
        },
        format="json",
    )
    assert res.status_code == status.HTTP_201_CREATED
    assert Decimal(res.data["total_children"]) == Decimal("300.00")
