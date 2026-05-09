from django.contrib import admin

from apps.opfinance.models import (
    CreditNote,
    CreditNoteLine,
    DebitNote,
    DebitNoteLine,
    Expense,
    ExpenseLine,
    Invoice,
    InvoiceLine,
    OperationalSequence,
    PaymentAllocation,
)


class ExpenseLineInline(admin.TabularInline):
    model = ExpenseLine
    extra = 0


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ("expense_no", "tenant", "job", "document_date", "status")
    inlines = [ExpenseLineInline]


class InvoiceLineInline(admin.TabularInline):
    model = InvoiceLine
    extra = 0


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ("invoice_no", "tenant", "job", "document_date", "status")
    inlines = [InvoiceLineInline]


class DebitNoteLineInline(admin.TabularInline):
    model = DebitNoteLine
    extra = 0


@admin.register(DebitNote)
class DebitNoteAdmin(admin.ModelAdmin):
    list_display = ("note_no", "tenant", "job", "document_date", "status")
    inlines = [DebitNoteLineInline]


class CreditNoteLineInline(admin.TabularInline):
    model = CreditNoteLine
    extra = 0


@admin.register(CreditNote)
class CreditNoteAdmin(admin.ModelAdmin):
    list_display = ("note_no", "tenant", "job", "document_date", "status")
    inlines = [CreditNoteLineInline]


@admin.register(OperationalSequence)
class OperationalSequenceAdmin(admin.ModelAdmin):
    list_display = ("tenant", "kind", "year", "last_sequence")


@admin.register(PaymentAllocation)
class PaymentAllocationAdmin(admin.ModelAdmin):
    list_display = ("tenant", "invoice", "expense", "allocated_amount_base")
