"""Serializers for operational finance documents."""

from __future__ import annotations

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from rest_framework import serializers

from apps.accounts.models import Account
from apps.air_export.models import AirExportHAWB, AirExportMAWB
from apps.air_import.models import AirImportHAWB
from apps.custom_clearance.models import ClearanceJobSheet
from apps.foundation.models import Branch, Currency, Job, JobModuleType, Party
from apps.opfinance.models import (
    CreditNote,
    CreditNoteLine,
    DebitNote,
    DebitNoteLine,
    Expense,
    ExpenseLine,
    Invoice,
    InvoiceLine,
    OperationalDocStatus,
    OperationalSequenceKind,
)
from apps.opfinance.services.numbers import generate_document_no
from apps.sea_export.models import SeaExportHBL as SeaExportHBLModel
from apps.sea_export.models import SeaExportMBL
from apps.sea_import.models import SeaImportHBL
from apps.trucking.models import TruckingTrip


class ExpenseLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExpenseLine
        fields = [
            "id",
            "line_no",
            "expense_account",
            "description",
            "amount",
            "amount_base",
            "trucking_expense_category",
        ]
        read_only_fields = ["id", "line_no", "amount_base"]


class ExpenseSerializer(serializers.ModelSerializer):
    lines = ExpenseLineSerializer(many=True, min_length=1)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Expense
        fields = [
            "id",
            "job",
            "module_type",
            "branch",
            "vendor_party",
            "expense_no",
            "document_date",
            "vendor_invoice_ref",
            "currency",
            "exchange_rate",
            "payable_account",
            "shipment_refs",
            "air_import_hawb",
            "air_export_hawb",
            "sea_import_hbl",
            "sea_export_hbl",
            "clearance_job_sheet",
            "trucking_trip",
            "narration",
            "status",
            "status_display",
            "posted_voucher",
            "lines",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "expense_no",
            "status",
            "status_display",
            "posted_voucher",
            "created_at",
            "updated_at",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if not request or not getattr(request.user, "tenant_id", None):
            return
        tenant = request.user.tenant
        self.fields["job"].queryset = Job.objects.filter(tenant=tenant)
        self.fields["branch"].queryset = Branch.objects.filter(tenant=tenant)
        self.fields["vendor_party"].queryset = Party.objects.filter(tenant=tenant)
        self.fields["currency"].queryset = Currency.objects.filter(tenant=tenant)
        self.fields["payable_account"].queryset = Account.objects.filter(tenant=tenant)
        if "air_import_hawb" in self.fields:
            self.fields["air_import_hawb"].queryset = AirImportHAWB.objects.filter(tenant=tenant)
        if "air_export_hawb" in self.fields:
            self.fields["air_export_hawb"].queryset = AirExportHAWB.objects.filter(tenant=tenant)
        if "sea_import_hbl" in self.fields:
            self.fields["sea_import_hbl"].queryset = SeaImportHBL.objects.filter(tenant=tenant)
        if "sea_export_hbl" in self.fields:
            self.fields["sea_export_hbl"].queryset = SeaExportHBLModel.objects.filter(tenant=tenant)
        if "clearance_job_sheet" in self.fields:
            self.fields["clearance_job_sheet"].queryset = ClearanceJobSheet.objects.filter(tenant=tenant)
        if "trucking_trip" in self.fields:
            self.fields["trucking_trip"].queryset = TruckingTrip.objects.filter(tenant=tenant)

    def validate_exchange_rate(self, value):
        if value is None or value <= 0:
            raise serializers.ValidationError("Exchange rate must be positive.")
        return value

    def validate(self, attrs):
        job = attrs.get("job") or getattr(self.instance, "job", None)
        mt = attrs.get("module_type") or getattr(self.instance, "module_type", None)
        if job and mt and job.module_type != mt:
            raise serializers.ValidationError({"module_type": "Must match the job module type."})
        ai_hawb = attrs.get("air_import_hawb") or getattr(self.instance, "air_import_hawb", None)
        ae_hawb = attrs.get("air_export_hawb") or getattr(self.instance, "air_export_hawb", None)
        si_hbl = attrs.get("sea_import_hbl") or getattr(self.instance, "sea_import_hbl", None)
        sx_hbl = attrs.get("sea_export_hbl") or getattr(self.instance, "sea_export_hbl", None)
        cjs = attrs.get("clearance_job_sheet") or getattr(self.instance, "clearance_job_sheet", None)
        tt = attrs.get("trucking_trip") or getattr(self.instance, "trucking_trip", None)
        if sum(1 for x in (ai_hawb, ae_hawb, si_hbl, sx_hbl, cjs, tt) if x) > 1:
            raise serializers.ValidationError(
                "Choose only one shipment reference (air HAWB, sea HBL, clearance job sheet, or trucking trip)."
            )
        hawb = ai_hawb or ae_hawb
        if hawb and job and hawb.job_id != job.pk:
            raise serializers.ValidationError({"job": "Must match the selected HAWB job."})
        if si_hbl and job and si_hbl.job_id != job.pk:
            raise serializers.ValidationError({"job": "Must match the selected Sea Import HBL job."})
        if sx_hbl and job and sx_hbl.job_id != job.pk:
            raise serializers.ValidationError({"job": "Must match the selected Sea Export HBL job."})
        if cjs and job and cjs.job_id != job.pk:
            raise serializers.ValidationError({"job": "Must match the clearance job sheet job."})
        if tt and job and tt.trucking_container.job_id != job.pk:
            raise serializers.ValidationError({"job": "Must match the trucking trip job."})
        ref = attrs.get("vendor_invoice_ref")
        if ref is None and self.instance:
            ref = self.instance.vendor_invoice_ref
        if mt == JobModuleType.SEA_EXPORT and not (str(ref or "").strip()):
            raise serializers.ValidationError(
                {"vendor_invoice_ref": "Vendor invoice reference is required for Sea Export expenses."}
            )
        return attrs

    def create(self, validated_data):
        lines_data = validated_data.pop("lines")
        user = self.context["request"].user
        validated_data["tenant"] = user.tenant
        validated_data = self._merge_hawb_shipment_refs(validated_data)
        validated_data["expense_no"] = generate_document_no(
            tenant=user.tenant,
            kind=OperationalSequenceKind.EXPENSE,
            ref_date=validated_data["document_date"],
        )
        validated_data["created_by"] = user
        validated_data["updated_by"] = user
        with transaction.atomic():
            try:
                expense = Expense.objects.create(**validated_data)
            except DjangoValidationError as exc:
                detail = getattr(exc, "message_dict", None) or {"detail": exc.messages}
                raise serializers.ValidationError(detail) from exc
            except IntegrityError as exc:
                raise serializers.ValidationError(
                    {"vendor_invoice_ref": "Duplicate vendor invoice reference for this vendor."}
                ) from exc
            for i, row in enumerate(lines_data, start=1):
                row = dict(row)
                ExpenseLine.objects.create(expense=expense, line_no=row.pop("line_no", i), **row)
        return expense

    def update(self, instance, validated_data):
        if instance.status != OperationalDocStatus.DRAFT:
            raise serializers.ValidationError({"status": "Only draft expenses can be edited."})
        lines_data = validated_data.pop("lines", None)
        user = self.context["request"].user
        validated_data["updated_by"] = user
        validated_data = self._merge_hawb_shipment_refs(validated_data)
        with transaction.atomic():
            try:
                instance = super().update(instance, validated_data)
            except DjangoValidationError as exc:
                detail = getattr(exc, "message_dict", None) or {"detail": exc.messages}
                raise serializers.ValidationError(detail) from exc
            except IntegrityError as exc:
                raise serializers.ValidationError(
                    {"vendor_invoice_ref": "Duplicate vendor invoice reference for this vendor."}
                ) from exc
            if lines_data is not None:
                instance.lines.all().delete()
                for i, row in enumerate(lines_data, start=1):
                    row = dict(row)
                    ExpenseLine.objects.create(expense=instance, line_no=row.pop("line_no", i), **row)
        return instance

    def _merge_hawb_shipment_refs(self, validated_data):
        ai = validated_data.get("air_import_hawb")
        ae = validated_data.get("air_export_hawb")
        si = validated_data.get("sea_import_hbl")
        sx = validated_data.get("sea_export_hbl")
        cjs = validated_data.get("clearance_job_sheet")
        tt = validated_data.get("trucking_trip")
        if ai is None and ae is None and si is None and sx is None and cjs is None and tt is None and self.instance:
            ai = getattr(self.instance, "air_import_hawb", None)
            ae = getattr(self.instance, "air_export_hawb", None)
            si = getattr(self.instance, "sea_import_hbl", None)
            sx = getattr(self.instance, "sea_export_hbl", None)
            cjs = getattr(self.instance, "clearance_job_sheet", None)
            tt = getattr(self.instance, "trucking_trip", None)
        refs = dict(validated_data.get("shipment_refs") or {})
        if tt is not None:
            refs.setdefault("trip_no", tt.trip_no)
            refs.setdefault("container_no", tt.trucking_container.container_no)
            refs.setdefault("trucking_trip_id", str(tt.pk))
            validated_data["shipment_refs"] = refs
            return validated_data
        if cjs is not None:
            refs.setdefault("job_no", cjs.job.job_no)
            refs.setdefault("clearance_job_sheet_id", str(cjs.pk))
            validated_data["shipment_refs"] = refs
            return validated_data
        air = ai or ae
        if air is not None:
            refs.setdefault("hawb", air.hawb_no)
            refs.setdefault("mawb", air.mawb.mawb_no)
            validated_data["shipment_refs"] = refs
            return validated_data
        if si is not None:
            refs.setdefault("hbl", si.hbl_no)
            refs.setdefault("mbl", si.mbl.mbl_no)
            refs.setdefault("booking", si.mbl.booking.booking_no)
            validated_data["shipment_refs"] = refs
            return validated_data
        if sx is not None:
            refs.setdefault("hbl", sx.hbl_no)
            refs.setdefault("mbl", sx.mbl.mbl_no)
            refs.setdefault("booking", sx.mbl.booking.booking_no)
            validated_data["shipment_refs"] = refs
            return validated_data
        return validated_data


class InvoiceLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = InvoiceLine
        fields = ["id", "line_no", "revenue_account", "description", "amount", "amount_base"]
        read_only_fields = ["id", "line_no", "amount_base"]


class InvoiceSerializer(serializers.ModelSerializer):
    lines = InvoiceLineSerializer(many=True, min_length=1)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Invoice
        fields = [
            "id",
            "job",
            "module_type",
            "branch",
            "customer_party",
            "invoice_no",
            "document_date",
            "invoice_kind",
            "consolidation_role",
            "parent_invoice",
            "currency",
            "exchange_rate",
            "receivable_account",
            "shipment_refs",
            "air_import_hawb",
            "air_export_hawb",
            "air_export_mawb",
            "sea_import_hbl",
            "sea_export_mbl",
            "sea_export_hbl",
            "clearance_job_sheet",
            "trucking_trip",
            "narration",
            "status",
            "status_display",
            "posted_voucher",
            "lines",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "invoice_no",
            "status",
            "status_display",
            "posted_voucher",
            "created_at",
            "updated_at",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if not request or not getattr(request.user, "tenant_id", None):
            return
        tenant = request.user.tenant
        self.fields["job"].queryset = Job.objects.filter(tenant=tenant)
        self.fields["branch"].queryset = Branch.objects.filter(tenant=tenant)
        self.fields["customer_party"].queryset = Party.objects.filter(tenant=tenant)
        self.fields["currency"].queryset = Currency.objects.filter(tenant=tenant)
        self.fields["receivable_account"].queryset = Account.objects.filter(tenant=tenant)
        self.fields["parent_invoice"].queryset = Invoice.objects.filter(tenant=tenant)
        if "air_import_hawb" in self.fields:
            self.fields["air_import_hawb"].queryset = AirImportHAWB.objects.filter(tenant=tenant)
        if "air_export_hawb" in self.fields:
            self.fields["air_export_hawb"].queryset = AirExportHAWB.objects.filter(tenant=tenant)
        if "air_export_mawb" in self.fields:
            self.fields["air_export_mawb"].queryset = AirExportMAWB.objects.filter(tenant=tenant)
        if "sea_import_hbl" in self.fields:
            self.fields["sea_import_hbl"].queryset = SeaImportHBL.objects.filter(tenant=tenant)
        if "sea_export_mbl" in self.fields:
            self.fields["sea_export_mbl"].queryset = SeaExportMBL.objects.filter(tenant=tenant)
        if "sea_export_hbl" in self.fields:
            self.fields["sea_export_hbl"].queryset = SeaExportHBLModel.objects.filter(tenant=tenant)
        if "clearance_job_sheet" in self.fields:
            self.fields["clearance_job_sheet"].queryset = ClearanceJobSheet.objects.filter(tenant=tenant)
        if "trucking_trip" in self.fields:
            self.fields["trucking_trip"].queryset = TruckingTrip.objects.filter(tenant=tenant)

    def validate_exchange_rate(self, value):
        if value is None or value <= 0:
            raise serializers.ValidationError("Exchange rate must be positive.")
        return value

    def validate(self, attrs):
        job = attrs.get("job") or getattr(self.instance, "job", None)
        mt = attrs.get("module_type") or getattr(self.instance, "module_type", None)
        if job and mt and job.module_type != mt:
            raise serializers.ValidationError({"module_type": "Must match the job module type."})
        ai_hawb = attrs.get("air_import_hawb") or getattr(self.instance, "air_import_hawb", None)
        ae_hawb = attrs.get("air_export_hawb") or getattr(self.instance, "air_export_hawb", None)
        si_hbl = attrs.get("sea_import_hbl") or getattr(self.instance, "sea_import_hbl", None)
        sx_hbl = attrs.get("sea_export_hbl") or getattr(self.instance, "sea_export_hbl", None)
        cjs = attrs.get("clearance_job_sheet") or getattr(self.instance, "clearance_job_sheet", None)
        tt = attrs.get("trucking_trip") or getattr(self.instance, "trucking_trip", None)
        if sum(1 for x in (ai_hawb, ae_hawb, si_hbl, sx_hbl, cjs, tt) if x) > 1:
            raise serializers.ValidationError(
                "Choose only one shipment reference (air HAWB, sea HBL, clearance job sheet, or trucking trip)."
            )
        hawb = ai_hawb or ae_hawb
        if hawb and job and hawb.job_id != job.pk:
            raise serializers.ValidationError({"job": "Must match the selected HAWB job."})
        if si_hbl and job and si_hbl.job_id != job.pk:
            raise serializers.ValidationError({"job": "Must match the selected Sea Import HBL job."})
        if sx_hbl and job and sx_hbl.job_id != job.pk:
            raise serializers.ValidationError({"job": "Must match the selected Sea Export HBL job."})
        if cjs and job and cjs.job_id != job.pk:
            raise serializers.ValidationError({"job": "Must match the clearance job sheet job."})
        if tt and job and tt.trucking_container.job_id != job.pk:
            raise serializers.ValidationError({"job": "Must match the trucking trip job."})
        return attrs

    def create(self, validated_data):
        lines_data = validated_data.pop("lines")
        user = self.context["request"].user
        validated_data["tenant"] = user.tenant
        validated_data = self._merge_hawb_shipment_refs(validated_data)
        validated_data["invoice_no"] = generate_document_no(
            tenant=user.tenant,
            kind=OperationalSequenceKind.INVOICE,
            ref_date=validated_data["document_date"],
        )
        validated_data["created_by"] = user
        validated_data["updated_by"] = user
        with transaction.atomic():
            invoice = Invoice.objects.create(**validated_data)
            for i, row in enumerate(lines_data, start=1):
                row = dict(row)
                InvoiceLine.objects.create(invoice=invoice, line_no=row.pop("line_no", i), **row)
        return invoice

    def update(self, instance, validated_data):
        if instance.status != OperationalDocStatus.DRAFT:
            raise serializers.ValidationError({"status": "Only draft invoices can be edited."})
        lines_data = validated_data.pop("lines", None)
        user = self.context["request"].user
        validated_data["updated_by"] = user
        validated_data = self._merge_hawb_shipment_refs(validated_data)
        with transaction.atomic():
            instance = super().update(instance, validated_data)
            if lines_data is not None:
                instance.lines.all().delete()
                for i, row in enumerate(lines_data, start=1):
                    row = dict(row)
                    InvoiceLine.objects.create(invoice=instance, line_no=row.pop("line_no", i), **row)
        return instance

    def _merge_hawb_shipment_refs(self, validated_data):
        ai = validated_data.get("air_import_hawb")
        ae = validated_data.get("air_export_hawb")
        si = validated_data.get("sea_import_hbl")
        sx = validated_data.get("sea_export_hbl")
        cjs = validated_data.get("clearance_job_sheet")
        tt = validated_data.get("trucking_trip")
        if ai is None and ae is None and si is None and sx is None and cjs is None and tt is None and self.instance:
            ai = getattr(self.instance, "air_import_hawb", None)
            ae = getattr(self.instance, "air_export_hawb", None)
            si = getattr(self.instance, "sea_import_hbl", None)
            sx = getattr(self.instance, "sea_export_hbl", None)
            cjs = getattr(self.instance, "clearance_job_sheet", None)
            tt = getattr(self.instance, "trucking_trip", None)
        refs = dict(validated_data.get("shipment_refs") or {})
        if tt is not None:
            refs.setdefault("trip_no", tt.trip_no)
            refs.setdefault("container_no", tt.trucking_container.container_no)
            refs.setdefault("trucking_trip_id", str(tt.pk))
            validated_data["shipment_refs"] = refs
            return validated_data
        if cjs is not None:
            refs.setdefault("job_no", cjs.job.job_no)
            refs.setdefault("clearance_job_sheet_id", str(cjs.pk))
            validated_data["shipment_refs"] = refs
            return validated_data
        air = ai or ae
        if air is not None:
            refs.setdefault("hawb", air.hawb_no)
            refs.setdefault("mawb", air.mawb.mawb_no)
            validated_data["shipment_refs"] = refs
            return validated_data
        if si is not None:
            refs.setdefault("hbl", si.hbl_no)
            refs.setdefault("mbl", si.mbl.mbl_no)
            refs.setdefault("booking", si.mbl.booking.booking_no)
            validated_data["shipment_refs"] = refs
            return validated_data
        if sx is not None:
            refs.setdefault("hbl", sx.hbl_no)
            refs.setdefault("mbl", sx.mbl.mbl_no)
            refs.setdefault("booking", sx.mbl.booking.booking_no)
            validated_data["shipment_refs"] = refs
            return validated_data
        return validated_data


class DebitNoteLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = DebitNoteLine
        fields = ["id", "line_no", "revenue_account", "description", "amount", "amount_base"]
        read_only_fields = ["id", "line_no", "amount_base"]


class DebitNoteSerializer(serializers.ModelSerializer):
    lines = DebitNoteLineSerializer(many=True, min_length=1)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = DebitNote
        fields = [
            "id",
            "job",
            "module_type",
            "branch",
            "customer_party",
            "note_no",
            "document_date",
            "currency",
            "exchange_rate",
            "receivable_account",
            "shipment_refs",
            "narration",
            "status",
            "status_display",
            "posted_voucher",
            "lines",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "note_no",
            "status",
            "status_display",
            "posted_voucher",
            "created_at",
            "updated_at",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if not request or not getattr(request.user, "tenant_id", None):
            return
        tenant = request.user.tenant
        self.fields["job"].queryset = Job.objects.filter(tenant=tenant)
        self.fields["branch"].queryset = Branch.objects.filter(tenant=tenant)
        self.fields["customer_party"].queryset = Party.objects.filter(tenant=tenant)
        self.fields["currency"].queryset = Currency.objects.filter(tenant=tenant)
        self.fields["receivable_account"].queryset = Account.objects.filter(tenant=tenant)

    def validate_exchange_rate(self, value):
        if value is None or value <= 0:
            raise serializers.ValidationError("Exchange rate must be positive.")
        return value

    def validate(self, attrs):
        job = attrs.get("job") or getattr(self.instance, "job", None)
        mt = attrs.get("module_type") or getattr(self.instance, "module_type", None)
        if job and mt and job.module_type != mt:
            raise serializers.ValidationError({"module_type": "Must match the job module type."})
        return attrs

    def create(self, validated_data):
        lines_data = validated_data.pop("lines")
        user = self.context["request"].user
        validated_data["tenant"] = user.tenant
        validated_data["note_no"] = generate_document_no(
            tenant=user.tenant,
            kind=OperationalSequenceKind.DEBIT_NOTE,
            ref_date=validated_data["document_date"],
        )
        validated_data["created_by"] = user
        validated_data["updated_by"] = user
        with transaction.atomic():
            dn = DebitNote.objects.create(**validated_data)
            for i, row in enumerate(lines_data, start=1):
                row = dict(row)
                DebitNoteLine.objects.create(debit_note=dn, line_no=row.pop("line_no", i), **row)
        return dn

    def update(self, instance, validated_data):
        if instance.status != OperationalDocStatus.DRAFT:
            raise serializers.ValidationError({"status": "Only draft debit notes can be edited."})
        lines_data = validated_data.pop("lines", None)
        user = self.context["request"].user
        validated_data["updated_by"] = user
        with transaction.atomic():
            instance = super().update(instance, validated_data)
            if lines_data is not None:
                instance.lines.all().delete()
                for i, row in enumerate(lines_data, start=1):
                    row = dict(row)
                    DebitNoteLine.objects.create(debit_note=instance, line_no=row.pop("line_no", i), **row)
        return instance


class CreditNoteLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = CreditNoteLine
        fields = ["id", "line_no", "revenue_account", "description", "amount", "amount_base"]
        read_only_fields = ["id", "line_no", "amount_base"]


class CreditNoteSerializer(serializers.ModelSerializer):
    lines = CreditNoteLineSerializer(many=True, min_length=1)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = CreditNote
        fields = [
            "id",
            "job",
            "module_type",
            "branch",
            "customer_party",
            "note_no",
            "document_date",
            "currency",
            "exchange_rate",
            "receivable_account",
            "shipment_refs",
            "narration",
            "status",
            "status_display",
            "posted_voucher",
            "lines",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "note_no",
            "status",
            "status_display",
            "posted_voucher",
            "created_at",
            "updated_at",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if not request or not getattr(request.user, "tenant_id", None):
            return
        tenant = request.user.tenant
        self.fields["job"].queryset = Job.objects.filter(tenant=tenant)
        self.fields["branch"].queryset = Branch.objects.filter(tenant=tenant)
        self.fields["customer_party"].queryset = Party.objects.filter(tenant=tenant)
        self.fields["currency"].queryset = Currency.objects.filter(tenant=tenant)
        self.fields["receivable_account"].queryset = Account.objects.filter(tenant=tenant)

    def validate_exchange_rate(self, value):
        if value is None or value <= 0:
            raise serializers.ValidationError("Exchange rate must be positive.")
        return value

    def validate(self, attrs):
        job = attrs.get("job") or getattr(self.instance, "job", None)
        mt = attrs.get("module_type") or getattr(self.instance, "module_type", None)
        if job and mt and job.module_type != mt:
            raise serializers.ValidationError({"module_type": "Must match the job module type."})
        return attrs

    def create(self, validated_data):
        lines_data = validated_data.pop("lines")
        user = self.context["request"].user
        validated_data["tenant"] = user.tenant
        validated_data["note_no"] = generate_document_no(
            tenant=user.tenant,
            kind=OperationalSequenceKind.CREDIT_NOTE,
            ref_date=validated_data["document_date"],
        )
        validated_data["created_by"] = user
        validated_data["updated_by"] = user
        with transaction.atomic():
            cn = CreditNote.objects.create(**validated_data)
            for i, row in enumerate(lines_data, start=1):
                row = dict(row)
                CreditNoteLine.objects.create(credit_note=cn, line_no=row.pop("line_no", i), **row)
        return cn

    def update(self, instance, validated_data):
        if instance.status != OperationalDocStatus.DRAFT:
            raise serializers.ValidationError({"status": "Only draft credit notes can be edited."})
        lines_data = validated_data.pop("lines", None)
        user = self.context["request"].user
        validated_data["updated_by"] = user
        with transaction.atomic():
            instance = super().update(instance, validated_data)
            if lines_data is not None:
                instance.lines.all().delete()
                for i, row in enumerate(lines_data, start=1):
                    row = dict(row)
                    CreditNoteLine.objects.create(credit_note=instance, line_no=row.pop("line_no", i), **row)
        return instance


class CancelConfirmSerializer(serializers.Serializer):
    confirm = serializers.BooleanField(required=False, default=True)
