"""Accounting foundation API tests."""

from datetime import date
from decimal import Decimal

import pytest
from rest_framework import status

from apps.accounts.models import (
    Account,
    AccountingConfig,
    AccountType,
    ChequeStatus,
    LedgerEntry,
    ReportCategory,
    Voucher,
    VoucherStatus,
    VoucherType,
)
from apps.foundation.models import Currency
from apps.tenants.models import Tenant


@pytest.fixture
def tenant_currency_usd(db, tenant):
    return Currency.objects.create(tenant=tenant, code="USD", name="US Dollar", decimal_places=2)


@pytest.fixture
def tenant_currency_eur(db, tenant):
    return Currency.objects.create(tenant=tenant, code="EUR", name="Euro", decimal_places=2)


@pytest.fixture
def accounting_config(db, tenant, tenant_currency_usd):
    return AccountingConfig.objects.create(tenant=tenant, base_currency=tenant_currency_usd)


@pytest.fixture
def gl_bank(db, tenant, tenant_currency_usd):
    return Account.objects.create(
        tenant=tenant,
        account_type=AccountType.ASSET,
        code="1010",
        name="Bank",
        currency=tenant_currency_usd,
        report_category=ReportCategory.CASH_BANK,
    )


@pytest.fixture
def gl_equity(db, tenant, tenant_currency_usd):
    return Account.objects.create(
        tenant=tenant,
        account_type=AccountType.EQUITY,
        code="3000",
        name="Equity",
        currency=tenant_currency_usd,
        report_category=ReportCategory.BALANCE_SHEET_EQUITY,
    )


@pytest.fixture
def gl_bank_eur(db, tenant, tenant_currency_eur):
    return Account.objects.create(
        tenant=tenant,
        account_type=AccountType.ASSET,
        code="1020",
        name="EUR Bank",
        currency=tenant_currency_eur,
        report_category=ReportCategory.CASH_BANK,
    )


@pytest.mark.django_db
def test_balanced_voucher_posts_and_creates_ledger(
    api_client,
    tenant_owner,
    accounting_config,
    gl_bank,
    gl_equity,
    tenant_currency_usd,
):
    api_client.force_authenticate(user=tenant_owner)

    create_res = api_client.post(
        "/api/v1/tenant/accounts/vouchers/",
        {
            "voucher_type": VoucherType.JV,
            "voucher_date": str(date.today()),
            "reference_no": "REF-1",
            "narration": "Opening",
            "lines": [
                {
                    "account": gl_bank.id,
                    "currency": tenant_currency_usd.id,
                    "exchange_rate": "1",
                    "debit": "1000.00",
                    "credit": "0",
                },
                {
                    "account": gl_equity.id,
                    "currency": tenant_currency_usd.id,
                    "exchange_rate": "1",
                    "debit": "0",
                    "credit": "1000.00",
                },
            ],
        },
        format="json",
    )
    assert create_res.status_code == status.HTTP_201_CREATED
    vid = create_res.data["id"]

    post_res = api_client.post(f"/api/v1/tenant/accounts/vouchers/{vid}/post/")
    assert post_res.status_code == status.HTTP_200_OK
    assert post_res.data["status"] == VoucherStatus.POSTED

    assert LedgerEntry.objects.filter(voucher_id=vid).count() == 2

    tb = api_client.get(
        "/api/v1/tenant/accounts/reports/trial-balance/",
        {
            "date_from": str(date.today()),
            "date_to": str(date.today()),
        },
    )
    assert tb.status_code == status.HTTP_200_OK
    codes = {r["account_code"] for r in tb.data["results"]}
    assert "1010" in codes and "3000" in codes


@pytest.mark.django_db
def test_unbalanced_voucher_rejected_on_post(
    api_client,
    tenant_owner,
    accounting_config,
    gl_bank,
    gl_equity,
    tenant_currency_usd,
):
    api_client.force_authenticate(user=tenant_owner)

    create_res = api_client.post(
        "/api/v1/tenant/accounts/vouchers/",
        {
            "voucher_type": VoucherType.JV,
            "voucher_date": str(date.today()),
            "lines": [
                {
                    "account": gl_bank.id,
                    "currency": tenant_currency_usd.id,
                    "exchange_rate": "1",
                    "debit": "1000.00",
                    "credit": "0",
                },
                {
                    "account": gl_equity.id,
                    "currency": tenant_currency_usd.id,
                    "exchange_rate": "1",
                    "debit": "0",
                    "credit": "500.00",
                },
            ],
        },
        format="json",
    )
    assert create_res.status_code == status.HTTP_201_CREATED
    vid = create_res.data["id"]

    post_res = api_client.post(f"/api/v1/tenant/accounts/vouchers/{vid}/post/")
    assert post_res.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_foreign_currency_converted_to_base(
    api_client,
    tenant_owner,
    accounting_config,
    gl_bank_eur,
    gl_equity,
    tenant_currency_eur,
):
    api_client.force_authenticate(user=tenant_owner)

    create_res = api_client.post(
        "/api/v1/tenant/accounts/vouchers/",
        {
            "voucher_type": VoucherType.JV,
            "voucher_date": str(date.today()),
            "lines": [
                {
                    "account": gl_bank_eur.id,
                    "currency": tenant_currency_eur.id,
                    "exchange_rate": "1.10",
                    "debit": "100.00",
                    "credit": "0",
                },
                {
                    "account": gl_equity.id,
                    "currency": tenant_currency_eur.id,
                    "exchange_rate": "1.10",
                    "debit": "0",
                    "credit": "100.00",
                },
            ],
        },
        format="json",
    )
    assert create_res.status_code == status.HTTP_201_CREATED
    vid = create_res.data["id"]

    post_res = api_client.post(f"/api/v1/tenant/accounts/vouchers/{vid}/post/")
    assert post_res.status_code == status.HTTP_200_OK

    line = Voucher.objects.get(pk=vid).lines.order_by("line_no").first()
    assert line.amount_base_debit == Decimal("110.00")


@pytest.mark.django_db
def test_base_currency_line_requires_unit_exchange_rate(
    api_client,
    tenant_owner,
    accounting_config,
    gl_bank,
    gl_equity,
    tenant_currency_usd,
):
    api_client.force_authenticate(user=tenant_owner)

    res = api_client.post(
        "/api/v1/tenant/accounts/vouchers/",
        {
            "voucher_type": VoucherType.JV,
            "voucher_date": str(date.today()),
            "lines": [
                {
                    "account": gl_bank.id,
                    "currency": tenant_currency_usd.id,
                    "exchange_rate": "1.5",
                    "debit": "100.00",
                    "credit": "0",
                },
                {
                    "account": gl_equity.id,
                    "currency": tenant_currency_usd.id,
                    "exchange_rate": "1",
                    "debit": "0",
                    "credit": "100.00",
                },
            ],
        },
        format="json",
    )
    assert res.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_tenant_isolation_chart_account(
    api_client,
    tenant_owner,
    tenant_currency_usd,
):
    api_client.force_authenticate(user=tenant_owner)

    other = Tenant.objects.create(name="Other Co", slug="other-co", is_active=True)
    other_currency = Currency.objects.create(tenant=other, code="GBP", name="Pound", decimal_places=2)
    foreign_acct = Account.objects.create(
        tenant=other,
        account_type=AccountType.ASSET,
        code="Z99",
        name="Foreign",
        currency=other_currency,
    )

    res = api_client.post(
        "/api/v1/tenant/accounts/chart/",
        {
            "account_type": AccountType.ASSET,
            "code": "LOCAL",
            "name": "Local cash",
            "currency": tenant_currency_usd.id,
            "parent": foreign_acct.id,
        },
        format="json",
    )
    assert res.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_locked_period_blocks_posting(
    api_client,
    tenant_owner,
    accounting_config,
    gl_bank,
    gl_equity,
    tenant_currency_usd,
):
    accounting_config.transaction_lock_date = date(2020, 12, 31)
    accounting_config.save(update_fields=["transaction_lock_date"])

    api_client.force_authenticate(user=tenant_owner)

    create_res = api_client.post(
        "/api/v1/tenant/accounts/vouchers/",
        {
            "voucher_type": VoucherType.JV,
            "voucher_date": "2020-06-01",
            "lines": [
                {
                    "account": gl_bank.id,
                    "currency": tenant_currency_usd.id,
                    "exchange_rate": "1",
                    "debit": "100.00",
                    "credit": "0",
                },
                {
                    "account": gl_equity.id,
                    "currency": tenant_currency_usd.id,
                    "exchange_rate": "1",
                    "debit": "0",
                    "credit": "100.00",
                },
            ],
        },
        format="json",
    )
    assert create_res.status_code == status.HTTP_201_CREATED
    vid = create_res.data["id"]

    post_res = api_client.post(f"/api/v1/tenant/accounts/vouchers/{vid}/post/")
    assert post_res.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_cheque_lifecycle(api_client, tenant_owner, gl_bank):
    api_client.force_authenticate(user=tenant_owner)

    create_res = api_client.post(
        "/api/v1/tenant/accounts/cheques/",
        {
            "cheque_no": "CHQ-001",
            "bank_account": gl_bank.id,
            "issue_date": str(date.today()),
            "status": ChequeStatus.ISSUED,
            "amount": "2500.00",
        },
        format="json",
    )
    assert create_res.status_code == status.HTTP_201_CREATED
    cid = create_res.data["id"]

    patch_res = api_client.patch(
        f"/api/v1/tenant/accounts/cheques/{cid}/",
        {"status": ChequeStatus.CLEARED},
        format="json",
    )
    assert patch_res.status_code == status.HTTP_200_OK
    assert patch_res.data["status"] == ChequeStatus.CLEARED
