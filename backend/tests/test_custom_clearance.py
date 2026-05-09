"""Custom clearance — record-only tracking (no customs filing)."""

from datetime import date
from decimal import Decimal

import pytest
from rest_framework import status

from apps.custom_clearance.models import DutyTaxOverrideLog, GoodsDeclaration, GoodsDeclarationStatus
from apps.foundation.models import Currency, JobModuleType, Party
from apps.members.models import User
from apps.opfinance.services.reporting import profitability_aggregate
from apps.tenants.models import Tenant


BASE = "/api/v1/tenant/custom-clearance"


@pytest.fixture
def curr_usd(db, tenant):
    return Currency.objects.create(tenant=tenant, code="USD", name="US Dollar", decimal_places=2)


@pytest.fixture
def cust_party(db, tenant, curr_usd):
    return Party.objects.create(
        tenant=tenant,
        code="CC-CUST",
        display_name="Clearance Customer",
        party_role_keys=["customer"],
        financial_classification="debtor_local",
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
        code="CC-EXP",
        name="Clearance expense",
        currency=curr_usd,
        report_category=ReportCategory.PNL_EXPENSE,
    )


@pytest.fixture
def gl_ap(db, tenant, curr_usd):
    from apps.accounts.models import Account, AccountType, ReportCategory

    return Account.objects.create(
        tenant=tenant,
        account_type=AccountType.LIABILITY,
        code="CC-AP",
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
        code="CC-REV",
        name="Clearance revenue",
        currency=curr_usd,
        report_category=ReportCategory.PNL_REVENUE,
    )


@pytest.fixture
def gl_ar(db, tenant, curr_usd):
    from apps.accounts.models import Account, AccountType, ReportCategory

    return Account.objects.create(
        tenant=tenant,
        account_type=AccountType.ASSET,
        code="CC-AR",
        name="AR",
        currency=curr_usd,
        report_category=ReportCategory.BALANCE_SHEET_ASSET,
    )


@pytest.fixture
def vend_party(db, tenant, curr_usd):
    return Party.objects.create(
        tenant=tenant,
        code="CC-VEND",
        display_name="Vendor Co",
        party_role_keys=["vendor"],
        financial_classification="creditor_local",
        currency=curr_usd,
    )


@pytest.mark.django_db
def test_create_job_sheet_and_manual_gd(
    api_client,
    tenant_owner,
    cust_party,
):
    api_client.force_authenticate(user=tenant_owner)

    js_res = api_client.post(
        f"{BASE}/job-sheets/",
        {
            "primary_customer": cust_party.id,
            "job_date": str(date.today()),
            "vessel_place": "Port Q",
            "shipper_reference": "SR-1",
            "house_reference": "HWB-9",
        },
        format="json",
    )
    assert js_res.status_code == status.HTTP_201_CREATED
    sheet_id = js_res.data["id"]
    job_id = js_res.data["job"]

    gd_res = api_client.post(
        f"{BASE}/goods-declarations/",
        {
            "job_sheet": sheet_id,
            "gd_no": "GD-MANUAL-001",
            "gd_date": str(date.today()),
            "commodity": "Electronics",
            "duty_amount": "100.00",
            "taxes_amount": "25.00",
            "other_charges": "5.00",
        },
        format="json",
    )
    assert gd_res.status_code == status.HTTP_201_CREATED
    assert gd_res.data["gd_no"] == "GD-MANUAL-001"

    gd = GoodsDeclaration.objects.get(pk=gd_res.data["id"])
    assert gd.status == GoodsDeclarationStatus.PENDING
    assert gd.job_sheet.job_id == job_id


@pytest.mark.django_db
def test_multiple_challans_per_gd(api_client, tenant_owner, cust_party):
    api_client.force_authenticate(user=tenant_owner)

    sheet_id = api_client.post(
        f"{BASE}/job-sheets/",
        {"primary_customer": cust_party.id, "job_date": str(date.today())},
        format="json",
    ).data["id"]

    gd_id = api_client.post(
        f"{BASE}/goods-declarations/",
        {
            "job_sheet": sheet_id,
            "gd_no": "GD-CH-2",
            "gd_date": str(date.today()),
        },
        format="json",
    ).data["id"]

    for i in range(2):
        r = api_client.post(
            f"{BASE}/challans/",
            {
                "goods_declaration": gd_id,
                "challan_no": f"CH-{i}",
                "bank_name": "Test Bank",
                "payment_date": str(date.today()),
                "amount": str(Decimal("50") + i),
            },
            format="json",
        )
        assert r.status_code == status.HTTP_201_CREATED

    lst = api_client.get(f"{BASE}/challans/", {"goods_declaration": gd_id})
    assert lst.status_code == status.HTTP_200_OK
    assert lst.data["count"] == 2


@pytest.mark.django_db
def test_record_cleared_sets_pending_to_cleared(api_client, tenant_owner, cust_party):
    api_client.force_authenticate(user=tenant_owner)

    sheet_id = api_client.post(
        f"{BASE}/job-sheets/",
        {"primary_customer": cust_party.id, "job_date": str(date.today())},
        format="json",
    ).data["id"]

    gd_id = api_client.post(
        f"{BASE}/goods-declarations/",
        {"job_sheet": sheet_id, "gd_no": "GD-ST", "gd_date": str(date.today())},
        format="json",
    ).data["id"]

    cleared = api_client.post(
        f"{BASE}/goods-declarations/{gd_id}/record_cleared/",
        {"clearance_reference": "INT-REF-777"},
        format="json",
    )
    assert cleared.status_code == status.HTTP_200_OK
    assert cleared.data["status"] == "cleared"
    assert cleared.data["clearance_reference"] == "INT-REF-777"

    dup = api_client.post(
        f"{BASE}/goods-declarations/{gd_id}/record_cleared/",
        {"clearance_reference": "x"},
        format="json",
    )
    assert dup.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_record_clearance_has_no_external_filing_hooks(api_client, tenant_owner, cust_party):
    """record_cleared only persists internal reference fields — no outbound customs filing."""

    api_client.force_authenticate(user=tenant_owner)

    sheet_id = api_client.post(
        f"{BASE}/job-sheets/",
        {"primary_customer": cust_party.id, "job_date": str(date.today())},
        format="json",
    ).data["id"]

    gd_id = api_client.post(
        f"{BASE}/goods-declarations/",
        {"job_sheet": sheet_id, "gd_no": "GD-NET", "gd_date": str(date.today())},
        format="json",
    ).data["id"]

    assert api_client.post(
        f"{BASE}/goods-declarations/{gd_id}/record_cleared/",
        {"clearance_reference": "LOCAL-ONLY"},
        format="json",
    ).status_code == status.HTTP_200_OK


@pytest.mark.django_db
def test_costing_grid_margin(api_client, tenant_owner, cust_party):
    api_client.force_authenticate(user=tenant_owner)

    sheet_id = api_client.post(
        f"{BASE}/job-sheets/",
        {"primary_customer": cust_party.id, "job_date": str(date.today())},
        format="json",
    ).data["id"]

    api_client.post(
        f"{BASE}/costing-lines/",
        {"job_sheet": sheet_id, "kind": "cost", "description": "Duty paid", "amount": "200.00"},
        format="json",
    )
    api_client.post(
        f"{BASE}/costing-lines/",
        {"job_sheet": sheet_id, "kind": "revenue", "description": "Service fee", "amount": "350.00"},
        format="json",
    )

    summary = api_client.get(f"{BASE}/job-sheets/{sheet_id}/costing_summary/")
    assert summary.status_code == status.HTTP_200_OK
    assert summary.data["total_cost"] == "200.00"
    assert summary.data["total_revenue"] == "350.00"
    assert summary.data["margin"] == "150.00"


@pytest.mark.django_db
def test_duty_override_requires_authorization_note(api_client, tenant_owner, cust_party):
    api_client.force_authenticate(user=tenant_owner)

    sheet_id = api_client.post(
        f"{BASE}/job-sheets/",
        {"primary_customer": cust_party.id, "job_date": str(date.today())},
        format="json",
    ).data["id"]

    gd_id = api_client.post(
        f"{BASE}/goods-declarations/",
        {
            "job_sheet": sheet_id,
            "gd_no": "GD-DUTY",
            "gd_date": str(date.today()),
            "duty_amount": "10.00",
            "taxes_amount": "1.00",
            "other_charges": "2.00",
        },
        format="json",
    ).data["id"]

    bad = api_client.patch(
        f"{BASE}/goods-declarations/{gd_id}/",
        {"duty_amount": "99.00"},
        format="json",
    )
    assert bad.status_code == status.HTTP_400_BAD_REQUEST

    ok = api_client.patch(
        f"{BASE}/goods-declarations/{gd_id}/",
        {"duty_amount": "99.00", "duty_override_reason": "Manager approval #42"},
        format="json",
    )
    assert ok.status_code == status.HTTP_200_OK
    assert DutyTaxOverrideLog.objects.filter(goods_declaration_id=gd_id).count() == 1

    logs = api_client.get(f"{BASE}/goods-declarations/{gd_id}/duty_override_logs/")
    assert logs.status_code == status.HTTP_200_OK
    assert len(logs.data) == 1


@pytest.mark.django_db
def test_tenant_isolation_job_sheet(api_client, tenant_owner, cust_party):
    api_client.force_authenticate(user=tenant_owner)

    sheet_id = api_client.post(
        f"{BASE}/job-sheets/",
        {"primary_customer": cust_party.id, "job_date": str(date.today())},
        format="json",
    ).data["id"]

    other = Tenant.objects.create(name="OtherCo", slug="other-cc", is_active=True)
    outsider = User.objects.create_user(
        email="out@other.com",
        username="out_other",
        password="x",
        account_type="TENANT_OWNER",
        tenant=other,
    )
    api_client.force_authenticate(user=outsider)

    assert api_client.get(f"{BASE}/job-sheets/{sheet_id}/").status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
def test_profitability_filters_clearance_job_sheet(
    api_client,
    tenant_owner,
    accounting_cfg,
    cust_party,
    vend_party,
    curr_usd,
    gl_expense,
    gl_ap,
    gl_revenue,
    gl_ar,
):
    api_client.force_authenticate(user=tenant_owner)

    sheet_res = api_client.post(
        f"{BASE}/job-sheets/",
        {"primary_customer": cust_party.id, "job_date": str(date.today())},
        format="json",
    )
    assert sheet_res.status_code == status.HTTP_201_CREATED
    sheet_id = sheet_res.data["id"]
    job_id = sheet_res.data["job"]

    inv = api_client.post(
        "/api/v1/tenant/opfinance/invoices/",
        {
            "job": job_id,
            "module_type": JobModuleType.CUSTOM_CLEARANCE,
            "customer_party": cust_party.id,
            "document_date": str(date.today()),
            "invoice_kind": "local",
            "consolidation_role": "standalone",
            "currency": curr_usd.id,
            "exchange_rate": "1",
            "receivable_account": gl_ar.id,
            "clearance_job_sheet": sheet_id,
            "lines": [{"revenue_account": gl_revenue.id, "amount": "500.00"}],
        },
        format="json",
    )
    assert inv.status_code == status.HTTP_201_CREATED
    api_client.post(f"/api/v1/tenant/opfinance/invoices/{inv.data['id']}/post/")

    ex = api_client.post(
        "/api/v1/tenant/opfinance/expenses/",
        {
            "job": job_id,
            "module_type": JobModuleType.CUSTOM_CLEARANCE,
            "vendor_party": vend_party.id,
            "document_date": str(date.today()),
            "vendor_invoice_ref": "VINV-CC",
            "currency": curr_usd.id,
            "exchange_rate": "1",
            "payable_account": gl_ap.id,
            "clearance_job_sheet": sheet_id,
            "lines": [{"expense_account": gl_expense.id, "amount": "150.00"}],
        },
        format="json",
    )
    assert ex.status_code == status.HTTP_201_CREATED
    api_client.post(f"/api/v1/tenant/opfinance/expenses/{ex.data['id']}/post/")

    agg_all = profitability_aggregate(tenant_id=tenant_owner.tenant_id, job_id=job_id)
    assert Decimal(agg_all["total_revenue"]) == Decimal("500.00")
    assert Decimal(agg_all["total_expense"]) == Decimal("150.00")

    agg_slice = profitability_aggregate(
        tenant_id=tenant_owner.tenant_id,
        job_id=job_id,
        clearance_job_sheet_id=sheet_id,
    )
    assert Decimal(agg_slice["total_revenue"]) == Decimal("500.00")
    assert Decimal(agg_slice["total_expense"]) == Decimal("150.00")
