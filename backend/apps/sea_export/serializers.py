"""Serializers for Sea Export."""

from __future__ import annotations

from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers

from apps.accounts.models import Account
from apps.foundation.models import Branch, Currency, Job, JobModuleType, Party, TradeDirection
from apps.opfinance.models import InvoiceKind
from apps.sea_export.models import (
    IncotermCode,
    SeaExportBooking,
    SeaExportBookingStatus,
    SeaExportContainer,
    SeaExportContainerStatus,
    SeaExportDocumentKind,
    SeaExportDocumentLog,
    SeaExportHBL,
    SeaExportLoadPlan,
    SeaExportLoadPlanLine,
    SeaExportMBL,
    SeaExportMBLStatus,
    SeaExportFreightType,
    SeaExportPort,
    SeaExportServiceType,
    SeaExportVessel,
)
from apps.sea_export.services.allocation import assert_allocation_within_hbl_cbm
from apps.sea_export.services.booking_job import (
    create_sea_export_job_for_booking,
    create_sea_export_job_for_hbl,
)
from apps.sea_export.services.numbers import generate_booking_no, generate_load_plan_transaction_no


class SeaExportPortSerializer(serializers.ModelSerializer):
    class Meta:
        model = SeaExportPort
        fields = ["id", "code", "name", "country", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

    def create(self, validated_data):
        validated_data["tenant"] = self.context["request"].user.tenant
        return super().create(validated_data)


class SeaExportVesselSerializer(serializers.ModelSerializer):
    class Meta:
        model = SeaExportVessel
        fields = ["id", "name", "imo_number", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

    def create(self, validated_data):
        validated_data["tenant"] = self.context["request"].user.tenant
        return super().create(validated_data)


class SeaExportBookingSerializer(serializers.ModelSerializer):
    job_no = serializers.CharField(source="job.job_no", read_only=True)

    class Meta:
        model = SeaExportBooking
        fields = [
            "id",
            "branch",
            "booking_no",
            "booking_date",
            "customer",
            "shipper",
            "job",
            "job_no",
            "pol",
            "pod",
            "final_destination",
            "freight_type",
            "service_type",
            "incoterms",
            "status",
            "notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "booking_no", "job", "job_no", "created_at", "updated_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if not request or not getattr(request.user, "tenant_id", None):
            return
        tenant = request.user.tenant
        self.fields["branch"].queryset = Branch.objects.filter(tenant=tenant)
        self.fields["customer"].queryset = Party.objects.filter(tenant=tenant)
        self.fields["shipper"].queryset = Party.objects.filter(tenant=tenant)
        self.fields["pol"].queryset = SeaExportPort.objects.filter(tenant=tenant)
        self.fields["pod"].queryset = SeaExportPort.objects.filter(tenant=tenant)

    @transaction.atomic
    def create(self, validated_data):
        user = self.context["request"].user
        tenant = user.tenant
        branch = validated_data.get("branch")
        booking_date = validated_data["booking_date"]
        job = create_sea_export_job_for_booking(
            tenant=tenant,
            branch=branch,
            customer=validated_data["customer"],
            shipper=validated_data["shipper"],
        )
        if branch:
            job.branch = branch
            job.save(update_fields=["branch", "updated_at"])
        return SeaExportBooking.objects.create(
            tenant=tenant,
            branch=branch,
            booking_no=generate_booking_no(tenant=tenant, ref_date=booking_date),
            booking_date=booking_date,
            customer=validated_data["customer"],
            shipper=validated_data["shipper"],
            job=job,
            pol=validated_data["pol"],
            pod=validated_data["pod"],
            final_destination=validated_data.get("final_destination") or "",
            freight_type=validated_data.get("freight_type") or SeaExportFreightType.PREPAID,
            service_type=validated_data.get("service_type") or SeaExportServiceType.FCL,
            incoterms=validated_data.get("incoterms") or IncotermCode.FOB,
            status=SeaExportBookingStatus.BOOKING_CREATED,
            notes=validated_data.get("notes") or "",
        )


class SeaExportBookingTransitionSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=SeaExportBookingStatus.choices)


class SeaExportMBLSerializer(serializers.ModelSerializer):
    booking_no = serializers.CharField(source="booking.booking_no", read_only=True)
    job_no = serializers.CharField(source="job.job_no", read_only=True)

    class Meta:
        model = SeaExportMBL
        fields = [
            "id",
            "job",
            "job_no",
            "booking",
            "booking_no",
            "mbl_no",
            "shipping_line",
            "vessel",
            "voyage_no",
            "etd",
            "eta",
            "status",
            "notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "booking_no", "job_no", "created_at", "updated_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if not request or not getattr(request.user, "tenant_id", None):
            return
        tenant = request.user.tenant
        self.fields["job"].queryset = Job.objects.filter(tenant=tenant, module_type=JobModuleType.SEA_EXPORT)
        self.fields["booking"].queryset = SeaExportBooking.objects.filter(tenant=tenant)
        self.fields["shipping_line"].queryset = Party.objects.filter(tenant=tenant)
        self.fields["vessel"].queryset = SeaExportVessel.objects.filter(tenant=tenant)

    def validate_mbl_no(self, value):
        s = (value or "").strip()
        if not s:
            raise serializers.ValidationError("MBL number is required (manually entered).")
        return s

    def validate_job(self, job: Job):
        if job.module_type != JobModuleType.SEA_EXPORT or job.direction != TradeDirection.EXPORT:
            raise serializers.ValidationError("Job must be a Sea Export export job.")
        return job

    def validate(self, attrs):
        booking = attrs.get("booking") or getattr(self.instance, "booking", None)
        job = attrs.get("job") or getattr(self.instance, "job", None)
        if booking and job and booking.job_id != job.pk:
            raise serializers.ValidationError({"job": "Job must be the booking foundation job."})
        return attrs

    def create(self, validated_data):
        validated_data["tenant"] = self.context["request"].user.tenant
        return super().create(validated_data)


class SeaExportHBLSerializer(serializers.ModelSerializer):
    job_no = serializers.CharField(source="job.job_no", read_only=True)
    mbl_no = serializers.CharField(source="mbl.mbl_no", read_only=True)

    class Meta:
        model = SeaExportHBL
        fields = [
            "id",
            "mbl",
            "mbl_no",
            "job",
            "job_no",
            "hbl_no",
            "shipper",
            "consignee",
            "notify_party",
            "cargo_description",
            "cbm",
            "packages",
            "gross_weight_kg",
            "cargo_details",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "job", "job_no", "mbl_no", "created_at", "updated_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if not request or not getattr(request.user, "tenant_id", None):
            return
        tenant = request.user.tenant
        self.fields["mbl"].queryset = SeaExportMBL.objects.filter(tenant=tenant)
        self.fields["shipper"].queryset = Party.objects.filter(tenant=tenant)
        self.fields["consignee"].queryset = Party.objects.filter(tenant=tenant)
        self.fields["notify_party"].queryset = Party.objects.filter(tenant=tenant)

    def validate_cbm(self, value):
        if value < 0:
            raise serializers.ValidationError("CBM cannot be negative.")
        return value

    @transaction.atomic
    def create(self, validated_data):
        mbl = validated_data["mbl"]
        bk = mbl.booking
        user = self.context["request"].user
        job = create_sea_export_job_for_hbl(
            tenant=user.tenant,
            branch=bk.branch,
            customer=validated_data["shipper"],
            shipper=validated_data["shipper"],
            consignee=validated_data["consignee"],
            origin=bk.pol.name,
            destination=bk.pod.name,
        )
        validated_data["tenant"] = user.tenant
        validated_data["job"] = job
        return super().create(validated_data)


class SeaExportContainerSerializer(serializers.ModelSerializer):
    hbl_no = serializers.CharField(source="hbl.hbl_no", read_only=True)

    class Meta:
        model = SeaExportContainer
        fields = [
            "id",
            "hbl",
            "hbl_no",
            "job",
            "container_no",
            "size_ft",
            "equipment_type",
            "seal_no",
            "gross_weight_kg",
            "net_weight_kg",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "job", "hbl_no", "created_at", "updated_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if not request or not getattr(request.user, "tenant_id", None):
            return
        tenant = request.user.tenant
        self.fields["hbl"].queryset = SeaExportHBL.objects.filter(tenant=tenant)

    @transaction.atomic
    def create(self, validated_data):
        hbl = validated_data["hbl"]
        validated_data["tenant"] = self.context["request"].user.tenant
        validated_data["job"] = hbl.job
        return super().create(validated_data)


class SeaExportContainerTransitionSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=SeaExportContainerStatus.choices)


class SeaExportLoadPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = SeaExportLoadPlan
        fields = [
            "id",
            "transaction_no",
            "vessel",
            "voyage_no",
            "sailing_date",
            "remarks",
            "mbl",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "transaction_no", "created_at", "updated_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if not request or not getattr(request.user, "tenant_id", None):
            return
        tenant = request.user.tenant
        self.fields["vessel"].queryset = SeaExportVessel.objects.filter(tenant=tenant)
        self.fields["mbl"].queryset = SeaExportMBL.objects.filter(tenant=tenant)

    def create(self, validated_data):
        user = self.context["request"].user
        validated_data["tenant"] = user.tenant
        validated_data["transaction_no"] = generate_load_plan_transaction_no(tenant=user.tenant)
        return super().create(validated_data)


class SeaExportLoadPlanLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = SeaExportLoadPlanLine
        fields = [
            "id",
            "load_plan",
            "container",
            "seal_no",
            "booking",
            "hbl",
            "allocated_cbm",
            "allocated_weight_kg",
            "allocated_packages",
            "remarks",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if not request or not getattr(request.user, "tenant_id", None):
            return
        tenant = request.user.tenant
        self.fields["load_plan"].queryset = SeaExportLoadPlan.objects.filter(tenant=tenant)
        self.fields["container"].queryset = SeaExportContainer.objects.filter(tenant=tenant)
        self.fields["booking"].queryset = SeaExportBooking.objects.filter(tenant=tenant)
        self.fields["hbl"].queryset = SeaExportHBL.objects.filter(tenant=tenant)

    def validate(self, attrs):
        hbl = attrs.get("hbl") or getattr(self.instance, "hbl", None)
        cbm = attrs.get("allocated_cbm")
        if cbm is None and self.instance:
            cbm = self.instance.allocated_cbm
        if hbl and cbm is not None:
            try:
                assert_allocation_within_hbl_cbm(
                    hbl=hbl,
                    allocated_cbm=cbm,
                    exclude_line_id=self.instance.pk if self.instance else None,
                )
            except DjangoValidationError as exc:
                raise serializers.ValidationError(exc.message_dict if hasattr(exc, "message_dict") else exc.messages)
        return attrs


class SeaExportDocumentLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = SeaExportDocumentLog
        fields = ["id", "kind", "mbl", "hbl", "booking", "generated_by", "created_at"]
        read_only_fields = fields


class MasterInvoiceLineSerializer(serializers.Serializer):
    hbl_id = serializers.IntegerField()
    revenue_account = serializers.PrimaryKeyRelatedField(queryset=Account.objects.none())
    description = serializers.CharField(required=False, allow_blank=True, default="")
    amount = serializers.DecimalField(max_digits=18, decimal_places=2)


class CreateSeaExportMasterInvoiceSerializer(serializers.Serializer):
    customer_party = serializers.PrimaryKeyRelatedField(queryset=Party.objects.none())
    currency = serializers.PrimaryKeyRelatedField(queryset=Currency.objects.none())
    exchange_rate = serializers.DecimalField(max_digits=24, decimal_places=12)
    receivable_account = serializers.PrimaryKeyRelatedField(queryset=Account.objects.none())
    document_date = serializers.DateField()
    invoice_kind = serializers.ChoiceField(default=InvoiceKind.LOCAL, choices=InvoiceKind.choices)
    lines = MasterInvoiceLineSerializer(many=True, min_length=1)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if not request or not getattr(request.user, "tenant_id", None):
            return
        tenant = request.user.tenant
        self.fields["customer_party"].queryset = Party.objects.filter(tenant=tenant)
        self.fields["currency"].queryset = Currency.objects.filter(tenant=tenant)
        self.fields["receivable_account"].queryset = Account.objects.filter(tenant=tenant)
        child = self.fields["lines"].child
        child.fields["revenue_account"].queryset = Account.objects.filter(tenant=tenant)
