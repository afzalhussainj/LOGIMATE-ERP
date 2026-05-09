"""Air Export module tests."""

from datetime import date
from decimal import Decimal

import pytest
from rest_framework import status

from apps.air_export.models import (
    AirExportCommissionRule,
    AirExportMAWB,
    CommissionBasis,
)
from apps.foundation.models import Job, JobModuleType, Party, TradeDirection
from apps.tenants.models import Tenant


@pytest.fixture
def curr_usd(db, tenant):
    from apps.foundation.models import Currency

    return Currency.objects.create(tenant=tenant, code="USD", name="US Dollar", decimal_places=2)


@pytest.fixture
def airline_party(db, tenant, curr_usd):
    return Party.objects.create(
        tenant=tenant,
        code="AE-AIR",
        display_name="Export Airline",
        party_role_keys=["airline"],
        financial_classification="creditor_foreign",
        currency=curr_usd,
    )


@pytest.fixture
def customer_party(db, tenant, curr_usd):
    return Party.objects.create(
        tenant=tenant,
        code="AE-CUST",
        display_name="Export Customer",
        party_role_keys=["customer"],
        financial_classification="debtor_local",
        currency=curr_usd,
    )


@pytest.fixture
def consignee_party(db, tenant, curr_usd):
    return Party.objects.create(
        tenant=tenant,
        code="AE-CONS",
        display_name="Overseas Consignee",
        party_role_keys=["consignee"],
        financial_classification="none",
        currency=curr_usd,
    )


@pytest.fixture
def vendor_party(db, tenant, curr_usd):
    return Party.objects.create(
        tenant=tenant,
        code="AE-VEND",
        display_name="Ops Vendor",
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
        code="5101",
        name="Air export expense",
        currency=curr_usd,
        report_category=ReportCategory.PNL_EXPENSE,
    )


@pytest.fixture
def gl_ap(db, tenant, curr_usd):
    from apps.accounts.models import Account, AccountType, ReportCategory

    return Account.objects.create(
        tenant=tenant,
        account_type=AccountType.LIABILITY,
        code="2101",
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
        code="4101",
        name="Air export revenue",
        currency=curr_usd,
        report_category=ReportCategory.PNL_REVENUE,
    )


@pytest.fixture
def gl_ar(db, tenant, curr_usd):
    from apps.accounts.models import Account, AccountType, ReportCategory

    return Account.objects.create(
        tenant=tenant,
        account_type=AccountType.ASSET,
        code="1101",
        name="AR",
        currency=curr_usd,
        report_category=ReportCategory.BALANCE_SHEET_ASSET,
    )


def _make_export_job(tenant, customer_party, suffix):
    return Job.objects.create(
        tenant=tenant,
        job_no=f"AE-JOB-{suffix}",
        module_type=JobModuleType.AIR_EXPORT,
        direction=TradeDirection.EXPORT,
        primary_customer=customer_party,
    )


@pytest.mark.django_db
def test_mawb_requires_existing_export_job(api_client, tenant_owner, airline_party, customer_party):
    api_client.force_authenticate(user=tenant_owner)
    bad_job = Job.objects.create(
        tenant=tenant_owner.tenant,
        job_no="WRONG-MOD",
        module_type=JobModuleType.AIR_IMPORT,
        direction=TradeDirection.IMPORT,
        primary_customer=customer_party,
    )
    r = api_client.post(
        "/api/v1/tenant/air-export/mawbs/",
        {"job": bad_job.id, "mawb_no": "999-11111111", "airline": airline_party.id},
        format="json",
    )
    assert r.status_code == status.HTTP_400_BAD_REQUEST

    good = _make_export_job(tenant_owner.tenant, customer_party, "1")
    r2 = api_client.post(
        "/api/v1/tenant/air-export/mawbs/",
        {"job": good.id, "mawb_no": "999-11111111", "airline": airline_party.id},
        format="json",
    )
    assert r2.status_code == status.HTTP_201_CREATED


@pytest.mark.django_db
def test_mawb_duplicate_and_hawb_under_mawb(api_client, tenant_owner, airline_party, customer_party, consignee_party):
    api_client.force_authenticate(user=tenant_owner)
    j_master = _make_export_job(tenant_owner.tenant, customer_party, "M")
    j_h = _make_export_job(tenant_owner.tenant, customer_party, "H1")
    m = api_client.post(
        "/api/v1/tenant/air-export/mawbs/",
        {"job": j_master.id, "mawb_no": "999-22222222", "airline": airline_party.id},
        format="json",
    )
    assert m.status_code == status.HTTP_201_CREATED
    dup = api_client.post(
        "/api/v1/tenant/air-export/mawbs/",
        {"job": j_master.id, "mawb_no": "999-22222222", "airline": airline_party.id},
        format="json",
    )
    assert dup.status_code == status.HTTP_400_BAD_REQUEST

    h = api_client.post(
        "/api/v1/tenant/air-export/hawbs/",
        {
            "mawb": m.data["id"],
            "job": j_h.id,
            "hawb_no": "H-AE-01",
            "consignee": consignee_party.id,
            "cargo_details": {"dimensions": [{"l": 10, "w": 10, "h": 10, "unit": "cm"}], "goods_description": "Widgets"},
        },
        format="json",
    )
    assert h.status_code == status.HTTP_201_CREATED

    dup_h = api_client.post(
        "/api/v1/tenant/air-export/hawbs/",
        {"mawb": m.data["id"], "job": _make_export_job(tenant_owner.tenant, customer_party, "H2").id, "hawb_no": "H-AE-01", "consignee": consignee_party.id},
        format="json",
    )
    assert dup_h.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_manifest_and_documents(api_client, tenant_owner, airline_party, customer_party, consignee_party):
    api_client.force_authenticate(user=tenant_owner)
    j_master = _make_export_job(tenant_owner.tenant, customer_party, "MF")
    j_h = _make_export_job(tenant_owner.tenant, customer_party, "HF")
    m = api_client.post(
        "/api/v1/tenant/air-export/mawbs/",
        {"job": j_master.id, "mawb_no": "999-33333333", "flight_no": "EK901"},
        format="json",
    )
    api_client.post(
        "/api/v1/tenant/air-export/hawbs/",
        {"mawb": m.data["id"], "job": j_h.id, "hawb_no": "H-MF", "consignee": consignee_party.id},
        format="json",
    )
    man = api_client.get(f"/api/v1/tenant/air-export/mawbs/{m.data['id']}/manifest/")
    assert man.status_code == status.HTTP_200_OK
    assert len(man.data["manifest"]["hawbs"]) == 1


@pytest.mark.django_db
def test_status_transition_strict(api_client, tenant_owner, airline_party, customer_party):
    api_client.force_authenticate(user=tenant_owner)
    j = _make_export_job(tenant_owner.tenant, customer_party, "ST")
    m = api_client.post(
        "/api/v1/tenant/air-export/mawbs/",
        {"job": j.id, "mawb_no": "999-44444444"},
        format="json",
    )
    bad = api_client.post(f"/api/v1/tenant/air-export/mawbs/{m.data['id']}/transition/", {"status": "shipped"}, format="json")
    assert bad.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_delete_hawb_blocked_when_mawb_shipped(api_client, tenant_owner, airline_party, customer_party, consignee_party):
    api_client.force_authenticate(user=tenant_owner)
    j_master = _make_export_job(tenant_owner.tenant, customer_party, "DL")
    j_h = _make_export_job(tenant_owner.tenant, customer_party, "DH")
    m = api_client.post(
        "/api/v1/tenant/air-export/mawbs/",
        {"job": j_master.id, "mawb_no": "999-55555555"},
        format="json",
    )
    mid = m.data["id"]
    h = api_client.post(
        "/api/v1/tenant/air-export/hawbs/",
        {"mawb": mid, "job": j_h.id, "hawb_no": "H-DL", "consignee": consignee_party.id},
        format="json",
    )
    for st in ["mawb_received", "booked", "shipped"]:
        api_client.post(f"/api/v1/tenant/air-export/mawbs/{mid}/transition/", {"status": st}, format="json")
    del_res = api_client.delete(f"/api/v1/tenant/air-export/hawbs/{h.data['id']}/")
    assert del_res.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_cargo_validation_negative_weight(api_client, tenant_owner, airline_party, customer_party, consignee_party):
    api_client.force_authenticate(user=tenant_owner)
    j_master = _make_export_job(tenant_owner.tenant, customer_party, "CG")
    j_h = _make_export_job(tenant_owner.tenant, customer_party, "CH")
    m = api_client.post(
        "/api/v1/tenant/air-export/mawbs/",
        {"job": j_master.id, "mawb_no": "999-66666666", "total_weight": "-1"},
        format="json",
    )
    assert m.status_code == status.HTTP_400_BAD_REQUEST

    m_ok = api_client.post(
        "/api/v1/tenant/air-export/mawbs/",
        {"job": j_master.id, "mawb_no": "999-77777777"},
        format="json",
    )
    bad_h = api_client.post(
        "/api/v1/tenant/air-export/hawbs/",
        {"mawb": m_ok.data["id"], "job": j_h.id, "hawb_no": "H-BAD", "consignee": consignee_party.id, "weight": "-5"},
        format="json",
    )
    assert bad_h.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_master_invoice_totals(api_client, tenant_owner, airline_party, customer_party, consignee_party, curr_usd, gl_revenue, gl_ar):
    api_client.force_authenticate(user=tenant_owner)
    j_master = _make_export_job(tenant_owner.tenant, customer_party, "INV-M")
    j1 = _make_export_job(tenant_owner.tenant, customer_party, "INV-1")
    j2 = _make_export_job(tenant_owner.tenant, customer_party, "INV-2")
    m = api_client.post(
        "/api/v1/tenant/air-export/mawbs/",
        {"job": j_master.id, "mawb_no": "999-88888888"},
        format="json",
    )
    h1 = api_client.post(
        "/api/v1/tenant/air-export/hawbs/",
        {"mawb": m.data["id"], "job": j1.id, "hawb_no": "H-I1", "consignee": consignee_party.id},
        format="json",
    )
    h2 = api_client.post(
        "/api/v1/tenant/air-export/hawbs/",
        {"mawb": m.data["id"], "job": j2.id, "hawb_no": "H-I2", "consignee": consignee_party.id},
        format="json",
    )
    res = api_client.post(
        f"/api/v1/tenant/air-export/mawbs/{m.data['id']}/create_master_invoice/",
        {
            "customer_party": customer_party.id,
            "currency": curr_usd.id,
            "exchange_rate": "1",
            "receivable_account": gl_ar.id,
            "document_date": str(date.today()),
            "invoice_kind": "local",
            "lines": [
                {"hawb_id": h1.data["id"], "revenue_account": gl_revenue.id, "amount": "100.00"},
                {"hawb_id": h2.data["id"], "revenue_account": gl_revenue.id, "amount": "250.50"},
            ],
        },
        format="json",
    )
    assert res.status_code == status.HTTP_201_CREATED
    assert Decimal(res.data["total_children"]) == Decimal("350.50")
    assert Decimal(res.data["master_line_total"]) == Decimal("350.50")


@pytest.mark.django_db
def test_commission_preview_fixed_amount(api_client, tenant_owner, customer_party):
    api_client.force_authenticate(user=tenant_owner)
    job = _make_export_job(tenant_owner.tenant, customer_party, "COM")
    rule = AirExportCommissionRule.objects.create(
        tenant_id=tenant_owner.tenant_id,
        name="Flat",
        basis=CommissionBasis.FIXED_AMOUNT,
        fixed_amount=Decimal("75.00"),
    )
    pr = api_client.get(
        "/api/v1/tenant/air-export/commission-preview/",
        {"job": job.id, "rule": rule.id},
    )
    assert pr.status_code == status.HTTP_200_OK
    assert pr.data["commission_amount"] == "75.00"


@pytest.mark.django_db
def test_expense_profitability_by_export_hawb(
    api_client,
    tenant_owner,
    accounting_cfg,
    airline_party,
    customer_party,
    consignee_party,
    vendor_party,
    curr_usd,
    gl_expense,
    gl_ap,
):
    api_client.force_authenticate(user=tenant_owner)
    j_master = _make_export_job(tenant_owner.tenant, customer_party, "PNL-M")
    j_h = _make_export_job(tenant_owner.tenant, customer_party, "PNL-H")
    m = api_client.post(
        "/api/v1/tenant/air-export/mawbs/",
        {"job": j_master.id, "mawb_no": "999-99000001"},
        format="json",
    )
    h = api_client.post(
        "/api/v1/tenant/air-export/hawbs/",
        {"mawb": m.data["id"], "job": j_h.id, "hawb_no": "H-PNL", "consignee": consignee_party.id},
        format="json",
    )
    ex = api_client.post(
        "/api/v1/tenant/opfinance/expenses/",
        {
            "job": j_h.id,
            "module_type": JobModuleType.AIR_EXPORT,
            "vendor_party": vendor_party.id,
            "document_date": str(date.today()),
            "currency": curr_usd.id,
            "exchange_rate": "1",
            "payable_account": gl_ap.id,
            "air_export_hawb": h.data["id"],
            "lines": [{"expense_account": gl_expense.id, "amount": "88.00"}],
        },
        format="json",
    )
    assert ex.status_code == status.HTTP_201_CREATED
    api_client.post(f"/api/v1/tenant/opfinance/expenses/{ex.data['id']}/post/")
    pr = api_client.get(
        "/api/v1/tenant/opfinance/profitability/",
        {"job": j_h.id, "air_export_hawb": h.data["id"]},
    )
    assert pr.status_code == status.HTTP_200_OK
    assert Decimal(pr.data["total_expense"]) == Decimal("88.00")


@pytest.mark.django_db
def test_tenant_isolation_mawb(api_client, tenant_owner, customer_party):
    from apps.foundation.models import Currency

    other = Tenant.objects.create(name="Other AE", slug="other-ae")
    c2 = Currency.objects.create(tenant=other, code="USD", name="US Dollar", decimal_places=2)
    p2 = Party.objects.create(
        tenant=other,
        code="P2",
        display_name="Other cust",
        party_role_keys=["customer"],
        financial_classification="debtor_local",
        currency=c2,
    )
    j2 = Job.objects.create(
        tenant=other,
        job_no="OJ1",
        module_type=JobModuleType.AIR_EXPORT,
        direction=TradeDirection.EXPORT,
        primary_customer=p2,
    )
    foreign_mawb = AirExportMAWB.objects.create(tenant=other, job=j2, mawb_no="999-00000001")
    api_client.force_authenticate(user=tenant_owner)
    res = api_client.get(f"/api/v1/tenant/air-export/mawbs/{foreign_mawb.id}/")
    assert res.status_code == status.HTTP_404_NOT_FOUND

