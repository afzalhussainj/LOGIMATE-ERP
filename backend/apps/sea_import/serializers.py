"""Serializers for Sea Import."""

from __future__ import annotations

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers

from apps.foundation.models import Branch, Job, Party
from apps.sea_import.models import (
    SeaImportBooking,
    SeaImportBookingWorkflow,
    SeaImportContainer,
    SeaImportContainerStatus,
    SeaImportContainerStatusHistory,
    SeaImportDeliveryOrder,
    SeaImportDemurrageDetention,
    SeaImportHBL,
    SeaImportMBL,
    SeaImportPort,
    SeaImportVessel,
)
from apps.sea_import.services.booking_job import create_sea_import_job_for_booking
from apps.sea_import.services.delivery_order import (
    assert_can_create_delivery_order,
)
from apps.sea_import.services.numbers import generate_booking_no, generate_delivery_order_no


class SeaImportPortSerializer(serializers.ModelSerializer):
    class Meta:
        model = SeaImportPort
        fields = ["id", "code", "name", "country", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

    def create(self, validated_data):
        validated_data["tenant"] = self.context["request"].user.tenant
        return super().create(validated_data)


class SeaImportVesselSerializer(serializers.ModelSerializer):
    class Meta:
        model = SeaImportVessel
        fields = ["id", "name", "imo_number", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

    def create(self, validated_data):
        validated_data["tenant"] = self.context["request"].user.tenant
        return super().create(validated_data)


class SeaImportBookingSerializer(serializers.ModelSerializer):
    job_no = serializers.CharField(source="job.job_no", read_only=True)

    class Meta:
        model = SeaImportBooking
        fields = [
            "id",
            "branch",
            "booking_no",
            "booking_date",
            "customer",
            "job",
            "job_no",
            "shipment_details",
            "workflow_stage",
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

    @transaction.atomic
    def create(self, validated_data):
        user = self.context["request"].user
        tenant = user.tenant
        branch = validated_data.get("branch")
        customer = validated_data["customer"]
        booking_date = validated_data["booking_date"]
        job = create_sea_import_job_for_booking(tenant=tenant, branch=branch, customer=customer)
        if branch:
            job.branch = branch
            job.save(update_fields=["branch", "updated_at"])
        booking = SeaImportBooking.objects.create(
            tenant=tenant,
            branch=branch,
            booking_no=generate_booking_no(tenant=tenant, ref_date=booking_date),
            booking_date=booking_date,
            customer=customer,
            job=job,
            shipment_details=validated_data.get("shipment_details") or {},
            workflow_stage=SeaImportBookingWorkflow.BOOKING_CREATED,
            notes=validated_data.get("notes") or "",
        )
        return booking

    def update(self, instance, validated_data):
        validated_data.pop("job", None)
        return super().update(instance, validated_data)


class SeaImportMBLSerializer(serializers.ModelSerializer):
    booking_no = serializers.CharField(source="booking.booking_no", read_only=True)
    job_id = serializers.IntegerField(source="booking.job_id", read_only=True)

    class Meta:
        model = SeaImportMBL
        fields = [
            "id",
            "booking",
            "booking_no",
            "job_id",
            "mbl_no",
            "shipping_line",
            "vessel",
            "voyage_no",
            "pol",
            "pod",
            "etd",
            "eta",
            "notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "booking_no", "job_id", "created_at", "updated_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if not request or not getattr(request.user, "tenant_id", None):
            return
        tenant = request.user.tenant
        self.fields["booking"].queryset = SeaImportBooking.objects.filter(tenant=tenant)
        self.fields["shipping_line"].queryset = Party.objects.filter(tenant=tenant)
        self.fields["vessel"].queryset = SeaImportVessel.objects.filter(tenant=tenant)
        self.fields["pol"].queryset = SeaImportPort.objects.filter(tenant=tenant)
        self.fields["pod"].queryset = SeaImportPort.objects.filter(tenant=tenant)

    def validate_booking(self, booking):
        if hasattr(booking, "mbl"):
            raise serializers.ValidationError("This booking already has an MBL.")
        return booking

    def create(self, validated_data):
        validated_data["tenant"] = self.context["request"].user.tenant
        return super().create(validated_data)


class SeaImportHBLSerializer(serializers.ModelSerializer):
    job_no = serializers.CharField(source="job.job_no", read_only=True)
    mbl_no = serializers.CharField(source="mbl.mbl_no", read_only=True)

    class Meta:
        model = SeaImportHBL
        fields = [
            "id",
            "mbl",
            "mbl_no",
            "job",
            "job_no",
            "hbl_no",
            "shipper",
            "consignee",
            "cargo_details",
            "gross_weight",
            "packages",
            "arrival_acknowledged_at",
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
        self.fields["mbl"].queryset = SeaImportMBL.objects.filter(tenant=tenant)
        self.fields["shipper"].queryset = Party.objects.filter(tenant=tenant)
        self.fields["consignee"].queryset = Party.objects.filter(tenant=tenant)

    @transaction.atomic
    def create(self, validated_data):
        mbl = validated_data["mbl"]
        job = mbl.booking.job
        validated_data["tenant"] = self.context["request"].user.tenant
        validated_data["job"] = job
        return super().create(validated_data)

    def validate(self, attrs):
        mbl = attrs.get("mbl") or getattr(self.instance, "mbl", None)
        job = attrs.get("job") or getattr(self.instance, "job", None)
        if mbl and job and job.pk != mbl.booking.job_id:
            raise serializers.ValidationError({"job": "Must match the booking job for this MBL."})
        return attrs


class SeaImportContainerSerializer(serializers.ModelSerializer):
    hbl_no = serializers.CharField(source="hbl.hbl_no", read_only=True)

    class Meta:
        model = SeaImportContainer
        fields = [
            "id",
            "hbl",
            "hbl_no",
            "job",
            "container_no",
            "size_ft",
            "equipment_type",
            "seal_no",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "job", "hbl_no", "status", "created_at", "updated_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if not request or not getattr(request.user, "tenant_id", None):
            return
        tenant = request.user.tenant
        self.fields["hbl"].queryset = SeaImportHBL.objects.filter(tenant=tenant)

    @transaction.atomic
    def create(self, validated_data):
        hbl = validated_data["hbl"]
        validated_data["tenant"] = self.context["request"].user.tenant
        validated_data["job"] = hbl.job
        return super().create(validated_data)


class SeaImportContainerTransitionSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=SeaImportContainerStatus.choices)
    note = serializers.CharField(required=False, allow_blank=True, max_length=512)


class SeaImportContainerStatusHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = SeaImportContainerStatusHistory
        fields = ["id", "container", "from_status", "to_status", "changed_by", "note", "created_at"]
        read_only_fields = fields


class SeaImportDemurrageDetentionSerializer(serializers.ModelSerializer):
    class Meta:
        model = SeaImportDemurrageDetention
        fields = [
            "id",
            "kind",
            "job",
            "container",
            "vendor_party",
            "free_days",
            "period_start",
            "period_end",
            "daily_rate",
            "billable_days",
            "calculated_amount",
            "notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "billable_days", "calculated_amount", "created_at", "updated_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if not request or not getattr(request.user, "tenant_id", None):
            return
        tenant = request.user.tenant
        self.fields["job"].queryset = Job.objects.filter(tenant=tenant, module_type="sea_import")
        self.fields["container"].queryset = SeaImportContainer.objects.filter(tenant=tenant)
        self.fields["vendor_party"].queryset = Party.objects.filter(tenant=tenant)

    def create(self, validated_data):
        validated_data["tenant"] = self.context["request"].user.tenant
        return super().create(validated_data)


class SeaImportDeliveryOrderSerializer(serializers.ModelSerializer):
    hbl_no = serializers.CharField(source="hbl.hbl_no", read_only=True)

    class Meta:
        model = SeaImportDeliveryOrder
        fields = [
            "id",
            "hbl",
            "hbl_no",
            "consignee",
            "do_number",
            "status",
            "issued_at",
            "release_instructions",
            "created_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "do_number",
            "status",
            "issued_at",
            "created_by",
            "hbl_no",
            "created_at",
            "updated_at",
        ]
        extra_kwargs = {"consignee": {"required": False}}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if not request or not getattr(request.user, "tenant_id", None):
            return
        tenant = request.user.tenant
        self.fields["hbl"].queryset = SeaImportHBL.objects.filter(tenant=tenant)
        self.fields["consignee"].queryset = Party.objects.filter(tenant=tenant)

    @transaction.atomic
    def create(self, validated_data):
        user = self.context["request"].user
        hbl = validated_data["hbl"]
        try:
            assert_can_create_delivery_order(hbl)
        except DjangoValidationError as exc:
            msg = getattr(exc, "message_dict", None) or list(exc.messages)
            raise serializers.ValidationError(msg) from exc
        validated_data["tenant"] = user.tenant
        validated_data["do_number"] = generate_delivery_order_no(tenant=user.tenant)
        validated_data["created_by"] = user
        validated_data.setdefault("consignee", hbl.consignee)
        return super().create(validated_data)


class SeaImportBookingAdvanceWorkflowSerializer(serializers.Serializer):
    pass
