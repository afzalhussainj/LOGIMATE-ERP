from django.contrib import admin

from apps.accounts.models import (
    Account,
    AccountingAuditLog,
    AccountingConfig,
    Cheque,
    LedgerEntry,
    Voucher,
    VoucherLine,
)


@admin.register(AccountingConfig)
class AccountingConfigAdmin(admin.ModelAdmin):
    list_display = ("tenant", "base_currency", "transaction_lock_date")


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "tenant", "account_type", "is_active")


class VoucherLineInline(admin.TabularInline):
    model = VoucherLine
    extra = 0


@admin.register(Voucher)
class VoucherAdmin(admin.ModelAdmin):
    list_display = ("voucher_no", "tenant", "voucher_type", "status", "voucher_date")
    inlines = [VoucherLineInline]


@admin.register(LedgerEntry)
class LedgerEntryAdmin(admin.ModelAdmin):
    list_display = ("entry_date", "tenant", "account", "amount_base_debit", "amount_base_credit")


@admin.register(Cheque)
class ChequeAdmin(admin.ModelAdmin):
    list_display = ("cheque_no", "tenant", "bank_account", "amount", "status")


@admin.register(AccountingAuditLog)
class AccountingAuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "tenant", "action", "object_type", "object_id")
