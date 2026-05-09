"""Air Import module tests."""

from datetime import date
from decimal import Decimal

import pytest
from rest_framework import status

from apps.accounts.models import Account, AccountingConfig, AccountType, ReportCategory
from apps.air_import.models import (
    AirImportDeliveryOrderStatus,
    AirImportHAWB,
    AirImportHAWBStatus,
    AirImportMAWB,
)
from apps.foundation.models import Currency, Job, JobModuleType, Party, TradeDirection
from apps.tenants.models import Tenant


@pytest.fixture
def curr_usd(db, tenant):
    return Currency.objects.create(tenant=tenant, code="USD", name="US Dollar", decimal_places=2)


@pytest.fixture
def airline_party(db, tenant, curr_usd):
    return Party.objects.create(
        tenant=tenant,
        code="AIR1",
        display_name="Test Airline",
        party_role_keys=["airline"],
        financial_classification="creditor_foreign",
        currency=curr_usd,
    )


@pytest.fixture
def consignee_party(db, tenant, curr_usd):
    return Party.objects.create(
        tenant=tenant,
        code="CONS1",
        display_name="Consignee Co",
        party_role_keys=["consignee", "customer"],
        financial_classification="debtor_local",
        currency=curr_usd,
    )


@pytest.fixture
def shipper_party(db, tenant, curr_usd):
    return Party.objects.create(
        tenant=tenant,
        code="SHIP1",
        display_name="Shipper Ltd",
        party_role_keys=["shipper"],
        financial_classification="none",
        currency=curr_usd,
    )


@pytest.fixture
def vendor_party(db, tenant, curr_usd):
    return Party.objects.create(
        tenant=tenant,
        code="VEND-AI",
        display_name="Vendor",
        party_role_keys=["vendor"],
        financial_classification="creditor_local",
        currency=curr_usd,
    )


@pytest.fixture
def accounting_cfg(db, tenant, curr_usd):
    return AccountingConfig.objects.create(tenant=tenant, base_currency=curr_usd)


@pytest.fixture
def gl_expense(db, tenant, curr_usd):
    return Account.objects.create(
        tenant=tenant,
        account_type=AccountType.EXPENSE,
        code="5100",
        name="Air expense",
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


@pytest.mark.django_db
def test_mawb_create_duplicate_rejected(api_client, tenant_owner, airline_party, curr_usd):
    api_client.force_authenticate(user=tenant_owner)
    payload = {
        "airline": airline_party.id,
        "mawb_no": "176-12345678",
        "flight_no": "EK501",
        "arrival_date": str(date.today()),
        "total_weight": "1000.000",
        "total_pieces": 10,
        "origin": "DXB",
        "destination": "KHI",
    }
    r1 = api_client.post("/api/v1/tenant/air-import/mawbs/", payload, format="json")
    assert r1.status_code == status.HTTP_201_CREATED
    r2 = api_client.post("/api/v1/tenant/air-import/mawbs/", payload, format="json")
    assert r2.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_hawb_creates_job_under_mawb(
    api_client,
    tenant_owner,
    tenant,
    airline_party,
    consignee_party,
    shipper_party,
    curr_usd,
):
    api_client.force_authenticate(user=tenant_owner)
    mawb_res = api_client.post(
        "/api/v1/tenant/air-import/mawbs/",
        {
            "airline": airline_party.id,
            "mawb_no": "176-99999999",
            "flight_no": "EK502",
            "arrival_date": str(date.today()),
            "origin": "DXB",
            "destination": "KHI",
        },
        format="json",
    )
    assert mawb_res.status_code == status.HTTP_201_CREATED
    mid = mawb_res.data["id"]

    hawb_res = api_client.post(
        "/api/v1/tenant/air-import/hawbs/",
        {
            "mawb": mid,
            "hawb_no": "HAWB-001",
            "consignee": consignee_party.id,
            "shipper": shipper_party.id,
            "weight": "123.456",
            "pieces": 3,
            "cargo_details": {"commodity": "electronics"},
        },
        format="json",
    )
    assert hawb_res.status_code == status.HTTP_201_CREATED
    assert hawb_res.data["job"]
    job = Job.objects.get(pk=hawb_res.data["job"])
    assert job.module_type == JobModuleType.AIR_IMPORT
    assert job.direction == TradeDirection.IMPORT
    assert job.primary_customer_id == consignee_party.id


@pytest.mark.django_db
def test_duplicate_hawb_rejected(
    api_client,
    tenant_owner,
    airline_party,
    consignee_party,
    shipper_party,
    curr_usd,
):
    api_client.force_authenticate(user=tenant_owner)
    m = api_client.post(
        "/api/v1/tenant/air-import/mawbs/",
        {"mawb_no": "176-11111111", "airline": airline_party.id},
        format="json",
    )
    mid = m.data["id"]
    api_client.post(
        "/api/v1/tenant/air-import/hawbs/",
        {"mawb": mid, "hawb_no": "H-DUP", "consignee": consignee_party.id},
        format="json",
    )
    dup = api_client.post(
        "/api/v1/tenant/air-import/hawbs/",
        {"mawb": mid, "hawb_no": "H-DUP", "consignee": consignee_party.id},
        format="json",
    )
    assert dup.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_manifest_contains_hawbs(api_client, tenant_owner, airline_party, consignee_party, curr_usd):
    api_client.force_authenticate(user=tenant_owner)
    m = api_client.post(
        "/api/v1/tenant/air-import/mawbs/",
        {"mawb_no": "176-22222222", "airline": airline_party.id},
        format="json",
    )
    api_client.post(
        "/api/v1/tenant/air-import/hawbs/",
        {"mawb": m.data["id"], "hawb_no": "H-MAN", "consignee": consignee_party.id},
        format="json",
    )
    mf = api_client.get(f"/api/v1/tenant/air-import/mawbs/{m.data['id']}/manifest/")
    assert mf.status_code == status.HTTP_200_OK
    assert mf.data["manifest"]["mawb_no"] == "176-22222222"
    assert len(mf.data["manifest"]["hawbs"]) == 1
    assert "html" in mf.data


@pytest.mark.django_db
def test_delivery_order_issue_updates_status(
    api_client,
    tenant_owner,
    airline_party,
    consignee_party,
    curr_usd,
):
    api_client.force_authenticate(user=tenant_owner)
    m = api_client.post(
        "/api/v1/tenant/air-import/mawbs/",
        {"mawb_no": "176-33333333", "airline": airline_party.id},
        format="json",
    )
    h = api_client.post(
        "/api/v1/tenant/air-import/hawbs/",
        {"mawb": m.data["id"], "hawb_no": "H-DO", "consignee": consignee_party.id},
        format="json",
    )
    gen = api_client.post(
        f"/api/v1/tenant/air-import/hawbs/{h.data['id']}/generate_delivery_order/",
        {"delivery_instructions": "Gate 3"},
        format="json",
    )
    assert gen.status_code == status.HTTP_201_CREATED
    do_id = gen.data["delivery_order"]["id"]

    patch = api_client.patch(
        f"/api/v1/tenant/air-import/delivery-orders/{do_id}/",
        {"status": AirImportDeliveryOrderStatus.ISSUED},
        format="json",
    )
    assert patch.status_code == status.HTTP_200_OK

    hawb = AirImportHAWB.objects.get(pk=h.data["id"])
    assert hawb.status == AirImportHAWBStatus.DELIVERED


@pytest.mark.django_db
def test_amendment_history_list(api_client, tenant_owner, airline_party, consignee_party, curr_usd):
    api_client.force_authenticate(user=tenant_owner)
    m = api_client.post(
        "/api/v1/tenant/air-import/mawbs/",
        {"mawb_no": "176-44444444", "airline": airline_party.id},
        format="json",
    )
    h = api_client.post(
        "/api/v1/tenant/air-import/hawbs/",
        {"mawb": m.data["id"], "hawb_no": "H-AMD", "consignee": consignee_party.id},
        format="json",
    )
    am = api_client.post(
        "/api/v1/tenant/air-import/amendments/",
        {
            "hawb": h.data["id"],
            "subject": "Weight correction",
            "body": "Corrected weight per airline.",
            "previous_snapshot": {"weight": "100"},
        },
        format="json",
    )
    assert am.status_code == status.HTTP_201_CREATED
    lst = api_client.get("/api/v1/tenant/air-import/amendments/", {"hawb": h.data["id"]})
    assert lst.status_code == status.HTTP_200_OK
    assert lst.data["count"] >= 1


@pytest.mark.django_db
def test_hawb_expense_affects_profitability_filtered_by_hawb(
    api_client,
    tenant_owner,
    accounting_cfg,
    airline_party,
    consignee_party,
    vendor_party,
    curr_usd,
    gl_expense,
    gl_ap,
):
    api_client.force_authenticate(user=tenant_owner)
    m = api_client.post(
        "/api/v1/tenant/air-import/mawbs/",
        {"mawb_no": "176-55555555", "airline": airline_party.id},
        format="json",
    )
    h = api_client.post(
        "/api/v1/tenant/air-import/hawbs/",
        {"mawb": m.data["id"], "hawb_no": "H-PNL", "consignee": consignee_party.id},
        format="json",
    )
    job_id = h.data["job"]
    ex = api_client.post(
        "/api/v1/tenant/opfinance/expenses/",
        {
            "job": job_id,
            "module_type": JobModuleType.AIR_IMPORT,
            "vendor_party": vendor_party.id,
            "document_date": str(date.today()),
            "currency": curr_usd.id,
            "exchange_rate": "1",
            "payable_account": gl_ap.id,
            "air_import_hawb": h.data["id"],
            "lines": [{"expense_account": gl_expense.id, "amount": "150.00"}],
        },
        format="json",
    )
    assert ex.status_code == status.HTTP_201_CREATED
    api_client.post(f"/api/v1/tenant/opfinance/expenses/{ex.data['id']}/post/")

    pr = api_client.get(
        "/api/v1/tenant/opfinance/profitability/",
        {"job": job_id, "hawb": "H-PNL"},
    )
    assert pr.status_code == status.HTTP_200_OK
    assert Decimal(pr.data["total_expense"]) == Decimal("150.00")


@pytest.mark.django_db
def test_tenant_isolation_mawb(api_client, tenant_owner, tenant, airline_party, curr_usd):
    other = Tenant.objects.create(name="Other", slug="other-ai")
    api_client.force_authenticate(user=tenant_owner)
    foreign_mawb = AirImportMAWB.objects.create(
        tenant=other,
        mawb_no="176-66666666",
    )
    res = api_client.get(f"/api/v1/tenant/air-import/mawbs/{foreign_mawb.id}/")
    assert res.status_code == status.HTTP_404_NOT_FOUND
