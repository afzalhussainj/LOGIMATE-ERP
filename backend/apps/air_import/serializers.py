"""Serializers for Air Import."""

from __future__ import annotations

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers

from apps.air_import.models import (
    AirImportAmendment,
    AirImportDeliveryOrder,
    AirImportDocumentSequenceKind,
    AirImportHAWB,
    AirImportHAWBStatus,
    AirImportMAWB,
    AirImportStatusHistory,
)
from apps.air_import.services.jobs import create_air_import_job_for_hawb
from apps.air_import.services.numbers import generate_document_no
from apps.foundation.models import Branch, Party


class AirImportMAWBSerializer(serializers.ModelSerializer):
    hawb_count = serializers.SerializerMethodField()

    class Meta:
        model = AirImportMAWB
        fields = [
            "id",
            "airline",
            "mawb_no",
            "flight_no",
            "arrival_date",
            "total_weight",
            "total_pieces",
            "origin",
            "destination",
            "notes",
            "hawb_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hawb_count", "created_at", "updated_at"]

    def get_hawb_count(self, obj):
        if hasattr(obj, "hawb_count"):
            return obj.hawb_count
        return obj.hawbs.count()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if not request or not getattr(request.user, "tenant_id", None):
            return
        tenant = request.user.tenant
        self.fields["airline"].queryset = Party.objects.filter(tenant=tenant)

    def create(self, validated_data):
        validated_data["tenant"] = self.context["request"].user.tenant
        try:
            return super().create(validated_data)
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.message_dict if hasattr(e, "message_dict") else e.messages)

    def update(self, instance, validated_data):
        return super().update(instance, validated_data)


class AirImportHAWBSerializer(serializers.ModelSerializer):
    job_no = serializers.CharField(source="job.job_no", read_only=True)
    mawb_no = serializers.CharField(source="mawb.mawb_no", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    branch = serializers.PrimaryKeyRelatedField(
        queryset=Branch.objects.all(),
        write_only=True,
        required=False,
        allow_null=True,
    )

    class Meta:
        model = AirImportHAWB
        fields = [
            "id",
            "mawb",
            "mawb_no",
            "hawb_no",
            "job",
            "job_no",
            "consignee",
            "shipper",
            "weight",
            "pieces",
            "cargo_details",
            "status",
            "status_display",
            "branch",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "job", "job_no", "mawb_no", "status_display", "created_at", "updated_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if not request or not getattr(request.user, "tenant_id", None):
            return
        tenant = request.user.tenant
        self.fields["mawb"].queryset = AirImportMAWB.objects.filter(tenant=tenant)
        self.fields["consignee"].queryset = Party.objects.filter(tenant=tenant)
        self.fields["shipper"].queryset = Party.objects.filter(tenant=tenant)
        self.fields["branch"].queryset = Branch.objects.filter(tenant=tenant)

    def create(self, validated_data):
        branch = validated_data.pop("branch", None)
        request = self.context["request"]
        tenant = request.user.tenant
        mawb = validated_data["mawb"]
        if mawb.tenant_id != tenant.id:
            raise serializers.ValidationError({"mawb": "Invalid MAWB."})
        consignee = validated_data["consignee"]
        shipper = validated_data.get("shipper")

        with transaction.atomic():
            job = create_air_import_job_for_hawb(
                tenant=tenant,
                branch=branch,
                consignee=consignee,
                shipper=shipper,
                origin=mawb.origin,
                destination=mawb.destination,
            )
            try:
                hawb = AirImportHAWB.objects.create(
                    tenant=tenant,
                    job=job,
                    **validated_data,
                )
            except DjangoValidationError as e:
                raise serializers.ValidationError(e.message_dict if hasattr(e, "message_dict") else e.messages)
        return hawb

    def update(self, instance, validated_data):
        validated_data.pop("branch", None)
        return super().update(instance, validated_data)


class AirImportHAWBTransitionSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=AirImportHAWBStatus.choices)
    note = serializers.CharField(required=False, allow_blank=True, default="")


class AirImportDeliveryOrderSerializer(serializers.ModelSerializer):
    hawb_no = serializers.CharField(source="hawb.hawb_no", read_only=True)

    class Meta:
        model = AirImportDeliveryOrder
        fields = [
            "id",
            "hawb",
            "hawb_no",
            "do_number",
            "status",
            "issued_at",
            "delivery_instructions",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "do_number", "issued_at", "hawb_no", "created_at", "updated_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if not request or not getattr(request.user, "tenant_id", None):
            return
        tenant = request.user.tenant
        self.fields["hawb"].queryset = AirImportHAWB.objects.filter(tenant=tenant)


class AirImportAmendmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = AirImportAmendment
        fields = [
            "id",
            "mawb",
            "hawb",
            "amendment_no",
            "subject",
            "body",
            "previous_snapshot",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "amendment_no", "created_at", "updated_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if not request or not getattr(request.user, "tenant_id", None):
            return
        tenant = request.user.tenant
        self.fields["mawb"].queryset = AirImportMAWB.objects.filter(tenant=tenant)
        self.fields["hawb"].queryset = AirImportHAWB.objects.filter(tenant=tenant)

    def validate(self, attrs):
        if not attrs.get("mawb") and not attrs.get("hawb"):
            raise serializers.ValidationError("Provide mawb and/or hawb.")
        return attrs

    def create(self, validated_data):
        request = self.context["request"]
        tenant = request.user.tenant
        validated_data["tenant"] = tenant
        validated_data["amendment_no"] = generate_document_no(
            tenant=tenant,
            kind=AirImportDocumentSequenceKind.AMENDMENT.value,
            ref_date=None,
            prefix="AMD",
        )
        validated_data["created_by"] = request.user
        return super().create(validated_data)


class AirImportStatusHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = AirImportStatusHistory
        fields = ["id", "hawb", "from_status", "to_status", "changed_by", "note", "created_at"]
        read_only_fields = fields
