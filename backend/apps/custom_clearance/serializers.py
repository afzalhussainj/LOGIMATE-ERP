"""Serializers — record clearance references only (no customs filing)."""

from __future__ import annotations

from decimal import Decimal

from django.db import transaction
from rest_framework import serializers

from apps.custom_clearance.models import (
    ClearanceCostingLine,
    ClearanceJobSheet,
    ClearancePaymentChallan,
    ClearanceStatusHistory,
    DutyTaxOverrideLog,
    GoodsDeclaration,
    GoodsDeclarationItem,
)
from apps.custom_clearance.services.costing import sheet_costing_summary
from apps.custom_clearance.services.job_sheet_job import create_clearance_job
from apps.foundation.models import Branch, Party
from apps.members.models import User


class ClearanceJobSheetSerializer(serializers.ModelSerializer):
    primary_customer = serializers.PrimaryKeyRelatedField(write_only=True, queryset=Party.objects.none(), required=False)
    job_no = serializers.CharField(source="job.job_no", read_only=True)
    customer_name = serializers.CharField(source="job.primary_customer.display_name", read_only=True)
    costing_summary = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = ClearanceJobSheet
        fields = [
            "id",
            "job",
            "job_no",
            "primary_customer",
            "customer_name",
            "branch",
            "job_date",
            "vessel_place",
            "shipper_reference",
            "house_reference",
            "packages",
            "weight_kg",
            "shipment_handled_by",
            "salesperson",
            "costing_summary",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "job", "job_no", "customer_name", "costing_summary", "created_at", "updated_at"]

    def get_costing_summary(self, obj: ClearanceJobSheet) -> dict[str, str]:
        return sheet_costing_summary(job_sheet=obj)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        tenant = getattr(request.user, "tenant", None) if request else None
        if tenant:
            self.fields["primary_customer"].queryset = Party.objects.filter(tenant=tenant)
            self.fields["branch"].queryset = Branch.objects.filter(tenant=tenant)
            self.fields["salesperson"].queryset = User.objects.filter(tenant=tenant)

    def validate(self, attrs):
        if self.instance is None and not attrs.get("primary_customer"):
            raise serializers.ValidationError({"primary_customer": "Required when creating a clearance job sheet."})
        return attrs

    def create(self, validated_data):
        primary_customer = validated_data.pop("primary_customer")
        request = self.context["request"]
        tenant = request.user.tenant
        branch = validated_data.get("branch")
        salesperson = validated_data.get("salesperson")
        with transaction.atomic():
            job = create_clearance_job(
                tenant=tenant,
                branch=branch,
                primary_customer=primary_customer,
                salesperson=salesperson,
            )
            sheet = ClearanceJobSheet.objects.create(tenant=tenant, job=job, **validated_data)
        return sheet

    def update(self, instance, validated_data):
        primary_customer = validated_data.pop("primary_customer", serializers.empty)
        branch = validated_data.pop("branch", serializers.empty)
        salesperson = validated_data.pop("salesperson", serializers.empty)
        with transaction.atomic():
            instance = super().update(instance, validated_data)
            ju = []
            if primary_customer is not serializers.empty and primary_customer is not None:
                instance.job.primary_customer = primary_customer
                ju.append("primary_customer_id")
            if branch is not serializers.empty:
                instance.job.branch = branch
                ju.append("branch_id")
            if salesperson is not serializers.empty:
                instance.job.salesperson = salesperson
                ju.append("salesperson_id")
            if ju:
                instance.job.save(update_fields=ju + ["updated_at"])
        return instance


class ClearanceStatusHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ClearanceStatusHistory
        fields = ["id", "from_status", "to_status", "changed_by", "notes", "created_at"]
        read_only_fields = fields


class DutyTaxOverrideLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = DutyTaxOverrideLog
        fields = [
            "id",
            "previous_duty_amount",
            "previous_taxes_amount",
            "previous_other_charges",
            "new_duty_amount",
            "new_taxes_amount",
            "new_other_charges",
            "reason",
            "authorized_by",
            "created_at",
        ]
        read_only_fields = fields


class GoodsDeclarationItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = GoodsDeclarationItem
        fields = ["id", "goods_declaration", "description", "hs_code", "quantity", "uom", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        tenant = getattr(request.user, "tenant", None) if request else None
        if tenant and "goods_declaration" in self.fields:
            self.fields["goods_declaration"].queryset = GoodsDeclaration.objects.filter(tenant=tenant)


class GoodsDeclarationSerializer(serializers.ModelSerializer):
    duty_override_reason = serializers.CharField(write_only=True, required=False, allow_blank=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    items = GoodsDeclarationItemSerializer(many=True, read_only=True)
    status_history = ClearanceStatusHistorySerializer(many=True, read_only=True)

    class Meta:
        model = GoodsDeclaration
        fields = [
            "id",
            "tenant",
            "job_sheet",
            "gd_no",
            "gd_date",
            "form_e",
            "form_e_date",
            "commodity",
            "container_reference",
            "duty_calculation_mode",
            "duty_amount",
            "taxes_amount",
            "other_charges",
            "duty_override_reason",
            "status",
            "status_display",
            "clearance_reference",
            "cleared_at",
            "cleared_by",
            "items",
            "status_history",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "tenant",
            "status",
            "clearance_reference",
            "cleared_at",
            "cleared_by",
            "status_display",
            "items",
            "status_history",
            "created_at",
            "updated_at",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        tenant = getattr(request.user, "tenant", None) if request else None
        if tenant and "job_sheet" in self.fields:
            self.fields["job_sheet"].queryset = ClearanceJobSheet.objects.filter(tenant=tenant)

    def create(self, validated_data):
        validated_data.pop("duty_override_reason", None)
        validated_data["tenant"] = self.context["request"].user.tenant
        return super().create(validated_data)

    def update(self, instance, validated_data):
        reason = validated_data.pop("duty_override_reason", "")

        def q(v):
            return Decimal(str(v)).quantize(Decimal("0.01"))

        new_duty = validated_data.get("duty_amount", instance.duty_amount)
        new_tax = validated_data.get("taxes_amount", instance.taxes_amount)
        new_other = validated_data.get("other_charges", instance.other_charges)

        changed = (
            q(new_duty) != q(instance.duty_amount)
            or q(new_tax) != q(instance.taxes_amount)
            or q(new_other) != q(instance.other_charges)
        )
        if changed:
            if not (reason or "").strip():
                raise serializers.ValidationError(
                    {
                        "duty_override_reason": (
                            "Authorization note required when changing duty, taxes, or other charges."
                        )
                    }
                )
            DutyTaxOverrideLog.objects.create(
                tenant=instance.tenant,
                goods_declaration=instance,
                previous_duty_amount=instance.duty_amount,
                previous_taxes_amount=instance.taxes_amount,
                previous_other_charges=instance.other_charges,
                new_duty_amount=q(new_duty),
                new_taxes_amount=q(new_tax),
                new_other_charges=q(new_other),
                reason=(reason or "").strip(),
                authorized_by=self.context["request"].user,
            )

        return super().update(instance, validated_data)


class ClearancePaymentChallanSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClearancePaymentChallan
        fields = ["id", "goods_declaration", "challan_no", "bank_name", "payment_date", "amount", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        tenant = getattr(request.user, "tenant", None) if request else None
        if tenant and "goods_declaration" in self.fields:
            self.fields["goods_declaration"].queryset = GoodsDeclaration.objects.filter(tenant=tenant)


class ClearanceCostingLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClearanceCostingLine
        fields = [
            "id",
            "job_sheet",
            "goods_declaration",
            "kind",
            "description",
            "amount",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        tenant = getattr(request.user, "tenant", None) if request else None
        if tenant:
            self.fields["job_sheet"].queryset = ClearanceJobSheet.objects.filter(tenant=tenant)
            self.fields["goods_declaration"].queryset = GoodsDeclaration.objects.filter(tenant=tenant)


class RecordClearedSerializer(serializers.Serializer):
    clearance_reference = serializers.CharField(max_length=128)


class RevertPendingSerializer(serializers.Serializer):
    notes = serializers.CharField(required=False, allow_blank=True, max_length=512)
