from django.contrib import admin

from apps.foundation.models import (
    Branch,
    Currency,
    DocumentReference,
    ExchangeRate,
    Job,
    JobNumberSequence,
    JobStatusHistory,
    Party,
)


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "tenant", "is_active")
    list_filter = ("is_active",)


@admin.register(Currency)
class CurrencyAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "tenant", "is_active")


@admin.register(ExchangeRate)
class ExchangeRateAdmin(admin.ModelAdmin):
    list_display = ("tenant", "base_currency", "quote_currency", "effective_date", "rate")


@admin.register(Party)
class PartyAdmin(admin.ModelAdmin):
    list_display = ("code", "display_name", "tenant", "is_active")


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ("job_no", "tenant", "module_type", "status", "created_at")


@admin.register(JobStatusHistory)
class JobStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ("job", "from_status", "to_status", "created_at")


@admin.register(JobNumberSequence)
class JobNumberSequenceAdmin(admin.ModelAdmin):
    list_display = ("tenant", "module_type", "year", "last_sequence")


@admin.register(DocumentReference)
class DocumentReferenceAdmin(admin.ModelAdmin):
    list_display = ("title", "tenant", "job", "party")
