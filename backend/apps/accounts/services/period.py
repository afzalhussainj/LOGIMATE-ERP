"""Financial period / lock checks."""

from __future__ import annotations

from datetime import date

from rest_framework.exceptions import ValidationError

from apps.accounts.models import AccountingConfig


def get_accounting_config_or_error(tenant_id: int) -> AccountingConfig:
    try:
        return AccountingConfig.objects.select_related("base_currency").get(tenant_id=tenant_id)
    except AccountingConfig.DoesNotExist as exc:
        raise ValidationError(
            {"detail": "Accounting is not configured for this tenant. Set base currency first."},
        ) from exc


def assert_voucher_date_allowed(*, tenant_id: int, voucher_date: date) -> AccountingConfig:
    cfg = get_accounting_config_or_error(tenant_id)
    if cfg.transaction_lock_date and voucher_date <= cfg.transaction_lock_date:
        raise ValidationError(
            {
                "voucher_date": (
                    f"Period is locked through {cfg.transaction_lock_date}. "
                    "Choose a later date or adjust the lock."
                )
            },
        )
    return cfg
