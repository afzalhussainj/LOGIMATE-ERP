"""Operational finance engine tests."""

from datetime import date
from decimal import Decimal

import pytest
from rest_framework import status

from apps.accounts.models import Account, AccountType, LedgerEntry, ReportCategory
from apps.foundation.models import Currency, Job, JobModuleType, Party, TradeDirection
from apps.opfinance.models import Expense, Invoice, OperationalDocStatus
from apps.tenants.models import Tenant


@pytest.fixture
def curr_usd(db, tenant):
    return Currency.objects.create(tenant=tenant, code="USD", name="US Dollar", decimal_places=2)


@pytest.fixture
def curr_eur(db, tenant):
    return Currency.objects.create(tenant=tenant, code="EUR", name="Euro", decimal_places=2)


@pytest.fixture
def accounting_cfg(db, tenant, curr_usd):
    from apps.accounts.models import AccountingConfig

    return AccountingConfig.objects.create(tenant=tenant, base_currency=curr_usd)


@pytest.fixture
def gl_expense(db, tenant, curr_usd):
    return Account.objects.create(
        tenant=tenant,
        account_type=AccountType.EXPENSE,
        code="5000",
        name="Freight expense",
        currency=curr_usd,
        report_category=ReportCategory.PNL_EXPENSE,
    )


@pytest.fixture
def gl_ap(db, tenant, curr_usd):
    return Account.objects.create(
        tenant=tenant,
        account_type=AccountType.LIABILITY,
        code="2000",
        name="Accounts payable",
        currency=curr_usd,
        report_category=ReportCategory.BALANCE_SHEET_LIABILITY,
    )


@pytest.fixture
def gl_revenue(db, tenant, curr_usd):
    return Account.objects.create(
        tenant=tenant,
        account_type=AccountType.REVENUE,
        code="4000",
        name="Freight revenue",
        currency=curr_usd,
        report_category=ReportCategory.PNL_REVENUE,
    )


@pytest.fixture
def gl_ar(db, tenant, curr_usd):
    return Account.objects.create(
        tenant=tenant,
        account_type=AccountType.ASSET,
        code="1200",
        name="Accounts receivable",
        currency=curr_usd,
        report_category=ReportCategory.BALANCE_SHEET_ASSET,
    )


@pytest.fixture
def cust_party(db, tenant, curr_usd):
    return Party.objects.create(
        tenant=tenant,
        code="CUST-OPS",
        display_name="Shipper Customer",
        party_role_keys=["customer"],
        financial_classification="debtor_local",
        currency=curr_usd,
    )


@pytest.fixture
def vend_party(db, tenant, curr_usd):
    return Party.objects.create(
        tenant=tenant,
        code="VEND-OPS",
        display_name="Ops Vendor",
        party_role_keys=["vendor"],
        financial_classification="creditor_local",
        currency=curr_usd,
    )


@pytest.fixture
def ops_job(db, tenant, cust_party):
    return Job.objects.create(
        tenant=tenant,
        job_no="OPS-JOB-1",
        module_type=JobModuleType.AIR_IMPORT,
        direction=TradeDirection.IMPORT,
        primary_customer=cust_party,
    )


@pytest.mark.django_db
def test_invoice_manual_entry_post_and_ledger(
    api_client,
    tenant_owner,
    accounting_cfg,
    ops_job,
    cust_party,
    curr_usd,
    gl_revenue,
    gl_ar,
):
    api_client.force_authenticate(user=tenant_owner)

    inv_res = api_client.post(
        "/api/v1/tenant/opfinance/invoices/",
        {
            "job": ops_job.id,
            "module_type": JobModuleType.AIR_IMPORT,
            "customer_party": cust_party.id,
            "document_date": str(date.today()),
            "invoice_kind": "local",
            "consolidation_role": "standalone",
            "currency": curr_usd.id,
            "exchange_rate": "1",
            "receivable_account": gl_ar.id,
            "lines": [
                {"revenue_account": gl_revenue.id, "description": "Line A", "amount": "600.00"},
                {"revenue_account": gl_revenue.id, "description": "Line B", "amount": "400.00"},
            ],
        },
        format="json",
    )
    assert inv_res.status_code == status.HTTP_201_CREATED
    iid = inv_res.data["id"]

    post_res = api_client.post(f"/api/v1/tenant/opfinance/invoices/{iid}/post/")
    assert post_res.status_code == status.HTTP_200_OK

    inv = Invoice.objects.get(pk=iid)
    assert inv.status == OperationalDocStatus.POSTED
    assert LedgerEntry.objects.filter(voucher_id=inv.posted_voucher_id).count() >= 2


@pytest.mark.django_db
def test_expense_post_updates_ledger(
    api_client,
    tenant_owner,
    accounting_cfg,
    ops_job,
    vend_party,
    curr_usd,
    gl_expense,
    gl_ap,
):
    api_client.force_authenticate(user=tenant_owner)

    res = api_client.post(
        "/api/v1/tenant/opfinance/expenses/",
        {
            "job": ops_job.id,
            "module_type": JobModuleType.AIR_IMPORT,
            "vendor_party": vend_party.id,
            "document_date": str(date.today()),
            "vendor_invoice_ref": "VINV-9",
            "currency": curr_usd.id,
            "exchange_rate": "1",
            "payable_account": gl_ap.id,
            "lines": [{"expense_account": gl_expense.id, "amount": "250.00"}],
        },
        format="json",
    )
    assert res.status_code == status.HTTP_201_CREATED
    eid = res.data["id"]

    post_res = api_client.post(f"/api/v1/tenant/opfinance/expenses/{eid}/post/")
    assert post_res.status_code == status.HTTP_200_OK

    exp = Expense.objects.get(pk=eid)
    assert LedgerEntry.objects.filter(voucher_id=exp.posted_voucher_id).count() >= 2


@pytest.mark.django_db
def test_job_profitability_calculation(
    api_client,
    tenant_owner,
    accounting_cfg,
    ops_job,
    cust_party,
    vend_party,
    curr_usd,
    gl_revenue,
    gl_ar,
    gl_expense,
    gl_ap,
):
    api_client.force_authenticate(user=tenant_owner)

    inv = api_client.post(
        "/api/v1/tenant/opfinance/invoices/",
        {
            "job": ops_job.id,
            "module_type": JobModuleType.AIR_IMPORT,
            "customer_party": cust_party.id,
            "document_date": str(date.today()),
            "invoice_kind": "local",
            "currency": curr_usd.id,
            "exchange_rate": "1",
            "receivable_account": gl_ar.id,
            "lines": [{"revenue_account": gl_revenue.id, "amount": "1000.00"}],
        },
        format="json",
    )
    api_client.post(f"/api/v1/tenant/opfinance/invoices/{inv.data['id']}/post/")

    ex = api_client.post(
        "/api/v1/tenant/opfinance/expenses/",
        {
            "job": ops_job.id,
            "module_type": JobModuleType.AIR_IMPORT,
            "vendor_party": vend_party.id,
            "document_date": str(date.today()),
            "currency": curr_usd.id,
            "exchange_rate": "1",
            "payable_account": gl_ap.id,
            "lines": [{"expense_account": gl_expense.id, "amount": "400.00"}],
        },
        format="json",
    )
    api_client.post(f"/api/v1/tenant/opfinance/expenses/{ex.data['id']}/post/")

    pr = api_client.get("/api/v1/tenant/opfinance/profitability/", {"job": ops_job.id})
    assert pr.status_code == status.HTTP_200_OK
    assert Decimal(pr.data["total_revenue"]) == Decimal("1000.00")
    assert Decimal(pr.data["total_expense"]) == Decimal("400.00")
    assert Decimal(pr.data["gross_profit"]) == Decimal("600.00")
    assert pr.data["profit_margin_pct"] == 60.0


@pytest.mark.django_db
def test_multi_currency_invoice_base_amount(
    api_client,
    tenant_owner,
    accounting_cfg,
    ops_job,
    cust_party,
    curr_eur,
    gl_revenue,
    gl_ar,
):
    api_client.force_authenticate(user=tenant_owner)

    res = api_client.post(
        "/api/v1/tenant/opfinance/invoices/",
        {
            "job": ops_job.id,
            "module_type": JobModuleType.AIR_IMPORT,
            "customer_party": cust_party.id,
            "document_date": str(date.today()),
            "invoice_kind": "foreign",
            "currency": curr_eur.id,
            "exchange_rate": "1.10",
            "receivable_account": gl_ar.id,
            "lines": [{"revenue_account": gl_revenue.id, "amount": "100.00"}],
        },
        format="json",
    )
    assert res.status_code == status.HTTP_201_CREATED
    iid = res.data["id"]
    api_client.post(f"/api/v1/tenant/opfinance/invoices/{iid}/post/")

    inv = Invoice.objects.get(pk=iid)
    ln = inv.lines.first()
    assert ln.amount_base == Decimal("110.00")


@pytest.mark.django_db
def test_tenant_isolation_expense_payable_account(
    api_client,
    tenant_owner,
    accounting_cfg,
    ops_job,
    vend_party,
    curr_usd,
    gl_expense,
):
    api_client.force_authenticate(user=tenant_owner)

    other = Tenant.objects.create(name="T2", slug="t2", is_active=True)
    other_curr = Currency.objects.create(tenant=other, code="USD", name="USD", decimal_places=2)
    foreign_ap = Account.objects.create(
        tenant=other,
        account_type=AccountType.LIABILITY,
        code="AP-X",
        name="Foreign AP",
        currency=other_curr,
    )

    res = api_client.post(
        "/api/v1/tenant/opfinance/expenses/",
        {
            "job": ops_job.id,
            "module_type": JobModuleType.AIR_IMPORT,
            "vendor_party": vend_party.id,
            "document_date": str(date.today()),
            "currency": curr_usd.id,
            "exchange_rate": "1",
            "payable_account": foreign_ap.id,
            "lines": [{"expense_account": gl_expense.id, "amount": "10.00"}],
        },
        format="json",
    )
    assert res.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_cannot_post_locked_expense_account(
    api_client,
    tenant_owner,
    accounting_cfg,
    ops_job,
    vend_party,
    curr_usd,
    gl_ap,
):
    api_client.force_authenticate(user=tenant_owner)

    locked = Account.objects.create(
        tenant=tenant_owner.tenant,
        account_type=AccountType.EXPENSE,
        code="5999",
        name="Locked expense",
        currency=curr_usd,
        is_locked=True,
    )

    res = api_client.post(
        "/api/v1/tenant/opfinance/expenses/",
        {
            "job": ops_job.id,
            "module_type": JobModuleType.AIR_IMPORT,
            "vendor_party": vend_party.id,
            "document_date": str(date.today()),
            "currency": curr_usd.id,
            "exchange_rate": "1",
            "payable_account": gl_ap.id,
            "lines": [{"expense_account": locked.id, "amount": "50.00"}],
        },
        format="json",
    )
    assert res.status_code == status.HTTP_201_CREATED
    eid = res.data["id"]

    post_res = api_client.post(f"/api/v1/tenant/opfinance/expenses/{eid}/post/")
    assert post_res.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_cancelled_invoice_excluded_from_profitability(
    api_client,
    tenant_owner,
    accounting_cfg,
    ops_job,
    cust_party,
    curr_usd,
    gl_revenue,
    gl_ar,
):
    api_client.force_authenticate(user=tenant_owner)

    inv = api_client.post(
        "/api/v1/tenant/opfinance/invoices/",
        {
            "job": ops_job.id,
            "module_type": JobModuleType.AIR_IMPORT,
            "customer_party": cust_party.id,
            "document_date": str(date.today()),
            "invoice_kind": "local",
            "currency": curr_usd.id,
            "exchange_rate": "1",
            "receivable_account": gl_ar.id,
            "lines": [{"revenue_account": gl_revenue.id, "amount": "300.00"}],
        },
        format="json",
    )
    iid = inv.data["id"]
    api_client.post(f"/api/v1/tenant/opfinance/invoices/{iid}/post/")
    api_client.post(f"/api/v1/tenant/opfinance/invoices/{iid}/cancel/", {}, format="json")

    pr = api_client.get("/api/v1/tenant/opfinance/profitability/", {"job": ops_job.id})
    assert pr.status_code == status.HTTP_200_OK
    assert Decimal(pr.data["total_revenue"]) == Decimal("0")
