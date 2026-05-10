"""Serializers for Air Export."""

from __future__ import annotations

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from apps.accounts.models import Account
from apps.air_export.models import (
    AirExportCommissionRule,
    AirExportDocumentLog,
    AirExportHAWB,
    AirExportMAWB,
    AirExportStatusHistory,
)
from apps.air_export.services.status import mawb_is_locked
from apps.foundation.models import Currency, Job, JobModuleType, Party, TradeDirection
from apps.opfinance.models import InvoiceKind


class AirExportMAWBSerializer(serializers.ModelSerializer):
    hawb_count = serializers.SerializerMethodField()
    job_no = serializers.CharField(source="job.job_no", read_only=True)

    class Meta:
        model = AirExportMAWB
        fields = [
            "id",
            "job",
            "job_no",
            "airline",
            "mawb_no",
            "flight_no",
            "departure_date",
            "origin",
            "destination",
            "total_weight",
            "total_pieces",
            "status",
            "notes",
            "hawb_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "job_no", "hawb_count", "status", "created_at", "updated_at"]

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
        self.fields["job"].queryset = Job.objects.filter(
            tenant=tenant,
            module_type=JobModuleType.AIR_EXPORT,
            direction=TradeDirection.EXPORT,
        )
        self.fields["airline"].queryset = Party.objects.filter(tenant=tenant)

    def validate_job(self, job: Job):
        if job.module_type != JobModuleType.AIR_EXPORT or job.direction != TradeDirection.EXPORT:
            raise serializers.ValidationError("Job must be an Air Export export job.")
        return job

    def validate(self, attrs):
        if self.instance and mawb_is_locked(self.instance.status):
            blocked = {"mawb_no", "job", "flight_no", "departure_date", "airline"}
            for k in blocked:
                if k in attrs:
                    raise serializers.ValidationError({k: "Cannot change this field after MAWB is shipped/completed."})
        return attrs

    def validate_cargo_totals(self, weight, pieces):
        if weight is not None and weight <= 0:
            raise serializers.ValidationError({"total_weight": "Total weight must be positive when provided."})
        if pieces is not None and pieces <= 0:
            raise serializers.ValidationError({"total_pieces": "Total pieces must be positive when provided."})

    def create(self, validated_data):
        self.validate_cargo_totals(validated_data.get("total_weight"), validated_data.get("total_pieces"))
        validated_data["tenant"] = self.context["request"].user.tenant
        try:
            return super().create(validated_data)
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.message_dict if hasattr(e, "message_dict") else e.messages)

    def update(self, instance, validated_data):
        self.validate_cargo_totals(
            validated_data.get("total_weight", instance.total_weight),
            validated_data.get("total_pieces", instance.total_pieces),
        )
        return super().update(instance, validated_data)


class AirExportHAWBSerializer(serializers.ModelSerializer):
    job_no = serializers.CharField(source="job.job_no", read_only=True)
    mawb_no = serializers.CharField(source="mawb.mawb_no", read_only=True)

    class Meta:
        model = AirExportHAWB
        fields = [
            "id",
            "mawb",
            "mawb_no",
            "job",
            "job_no",
            "hawb_no",
            "shipper",
            "consignee",
            "weight",
            "pieces",
            "cargo_details",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "job_no", "mawb_no", "status", "created_at", "updated_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if not request or not getattr(request.user, "tenant_id", None):
            return
        tenant = request.user.tenant
        self.fields["mawb"].queryset = AirExportMAWB.objects.filter(tenant=tenant)
        self.fields["job"].queryset = Job.objects.filter(
            tenant=tenant,
            module_type=JobModuleType.AIR_EXPORT,
            direction=TradeDirection.EXPORT,
        )
        self.fields["consignee"].queryset = Party.objects.filter(tenant=tenant)
        self.fields["shipper"].queryset = Party.objects.filter(tenant=tenant)

    def validate_job(self, job: Job):
        if AirExportHAWB.objects.filter(job=job).exclude(pk=getattr(self.instance, "pk", None)).exists():
            raise serializers.ValidationError("This job is already linked to another export HAWB.")
        return job

    def validate_cargo(self, attrs):
        w = attrs.get("weight")
        p = attrs.get("pieces")
        if w is not None and w <= 0:
            raise serializers.ValidationError({"weight": "Weight must be positive when provided."})
        if p is not None and p <= 0:
            raise serializers.ValidationError({"pieces": "Pieces must be positive when provided."})

    def validate(self, attrs):
        mawb = attrs.get("mawb") or getattr(self.instance, "mawb", None)
        if mawb and mawb_is_locked(mawb.status):
            if self.instance is None:
                raise serializers.ValidationError({"mawb": "Cannot add HAWBs after MAWB is shipped/completed."})
            blocked = {"mawb", "job", "hawb_no"}
            for k in blocked:
                if k in attrs:
                    raise serializers.ValidationError({k: "Cannot change consolidation after MAWB is shipped/completed."})

        cd = attrs.get("cargo_details") or getattr(self.instance, "cargo_details", None) or {}
        if isinstance(cd, dict):
            dims = cd.get("dimensions")
            if dims is not None and not isinstance(dims, list):
                raise serializers.ValidationError({"cargo_details": "dimensions must be a list when provided."})

        self.validate_cargo(attrs)
        return attrs

    def create(self, validated_data):
        tenant = self.context["request"].user.tenant
        mawb = validated_data["mawb"]
        if mawb.tenant_id != tenant.id:
            raise serializers.ValidationError({"mawb": "Invalid MAWB."})
        validated_data["tenant"] = tenant
        try:
            return super().create(validated_data)
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.message_dict if hasattr(e, "message_dict") else e.messages)


class AirExportStatusTransitionSerializer(serializers.Serializer):
    status = serializers.CharField()
    note = serializers.CharField(required=False, allow_blank=True, default="")


class AirExportCommissionRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = AirExportCommissionRule
        fields = [
            "id",
            "name",
            "basis",
            "percent_rate",
            "fixed_amount",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def create(self, validated_data):
        validated_data["tenant"] = self.context["request"].user.tenant
        return super().create(validated_data)


class AirExportDocumentLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AirExportDocumentLog
        fields = ["id", "kind", "mawb", "hawb", "title", "created_by", "created_at"]
        read_only_fields = fields


class AirExportStatusHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = AirExportStatusHistory
        fields = ["id", "mawb", "hawb", "from_status", "to_status", "changed_by", "note", "created_at"]
        read_only_fields = fields


class MasterInvoiceLineSerializer(serializers.Serializer):
    hawb_id = serializers.IntegerField()
    revenue_account = serializers.PrimaryKeyRelatedField(queryset=Account.objects.none())
    description = serializers.CharField(required=False, allow_blank=True, default="")
    amount = serializers.DecimalField(max_digits=18, decimal_places=2)


class CreateMasterInvoiceSerializer(serializers.Serializer):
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
