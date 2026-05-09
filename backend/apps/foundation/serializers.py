"""Serializers for foundation domain APIs."""

from __future__ import annotations

from django.contrib.auth import get_user_model
from rest_framework import serializers

from apps.foundation.models import (
    Branch,
    Currency,
    ExchangeRate,
    Job,
    JobStatus,
    JobStatusHistory,
    Party,
)
from apps.foundation.services.job_number import generate_job_no

User = get_user_model()


class BranchSerializer(serializers.ModelSerializer):
    class Meta:
        model = Branch
        fields = [
            "id",
            "code",
            "name",
            "address_line",
            "city",
            "country",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def create(self, validated_data):
        validated_data["tenant"] = self.context["request"].user.tenant
        return super().create(validated_data)


class CurrencySerializer(serializers.ModelSerializer):
    class Meta:
        model = Currency
        fields = [
            "id",
            "code",
            "name",
            "decimal_places",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def create(self, validated_data):
        validated_data["tenant"] = self.context["request"].user.tenant
        return super().create(validated_data)


class ExchangeRateSerializer(serializers.ModelSerializer):
    base_currency_code = serializers.CharField(source="base_currency.code", read_only=True)
    quote_currency_code = serializers.CharField(source="quote_currency.code", read_only=True)

    class Meta:
        model = ExchangeRate
        fields = [
            "id",
            "base_currency",
            "quote_currency",
            "base_currency_code",
            "quote_currency_code",
            "effective_date",
            "rate",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "base_currency_code",
            "quote_currency_code",
            "created_at",
            "updated_at",
        ]

    def create(self, validated_data):
        validated_data["tenant"] = self.context["request"].user.tenant
        return super().create(validated_data)


class PartySerializer(serializers.ModelSerializer):
    currency_code = serializers.CharField(source="currency.code", read_only=True)

    class Meta:
        model = Party
        fields = [
            "id",
            "branch",
            "code",
            "display_name",
            "legal_name",
            "party_role_keys",
            "financial_classification",
            "currency",
            "currency_code",
            "credit_limit",
            "email",
            "phone",
            "address_line1",
            "address_line2",
            "city",
            "country",
            "postal_code",
            "tax_id",
            "registration_number",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "currency_code", "created_at", "updated_at"]

    def create(self, validated_data):
        validated_data["tenant"] = self.context["request"].user.tenant
        return super().create(validated_data)

    def validate_currency(self, value):
        tenant = self.context["request"].user.tenant
        if value.tenant_id != tenant.id:
            raise serializers.ValidationError("Currency must belong to your tenant.")
        return value

    def validate_branch(self, value):
        if value is None:
            return value
        tenant = self.context["request"].user.tenant
        if value.tenant_id != tenant.id:
            raise serializers.ValidationError("Branch must belong to your tenant.")
        return value


class JobListSerializer(serializers.ModelSerializer):
    primary_customer_name = serializers.CharField(
        source="primary_customer.display_name", read_only=True
    )
    module_type_display = serializers.CharField(source="get_module_type_display", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Job
        fields = [
            "id",
            "job_no",
            "module_type",
            "module_type_display",
            "direction",
            "primary_customer",
            "primary_customer_name",
            "status",
            "status_display",
            "opened_at",
            "closed_at",
            "created_at",
        ]
        read_only_fields = fields


class JobSerializer(serializers.ModelSerializer):
    primary_customer_name = serializers.CharField(
        source="primary_customer.display_name", read_only=True
    )
    module_type_display = serializers.CharField(source="get_module_type_display", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    salesperson_email = serializers.EmailField(source="salesperson.email", read_only=True)

    class Meta:
        model = Job
        fields = [
            "id",
            "branch",
            "job_no",
            "module_type",
            "module_type_display",
            "direction",
            "primary_customer",
            "primary_customer_name",
            "shipper",
            "consignee",
            "origin",
            "destination",
            "salesperson",
            "salesperson_email",
            "status",
            "status_display",
            "opened_at",
            "closed_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "job_no",
            "primary_customer_name",
            "module_type_display",
            "status_display",
            "salesperson_email",
            "status",
            "opened_at",
            "closed_at",
            "created_at",
            "updated_at",
        ]

    def create(self, validated_data):
        request = self.context["request"]
        tenant = request.user.tenant
        validated_data["tenant"] = tenant
        branch = validated_data.get("branch")
        module_type = validated_data["module_type"]
        validated_data["job_no"] = generate_job_no(
            tenant=tenant,
            module_type=module_type,
            branch=branch,
        )
        validated_data.setdefault("status", JobStatus.DRAFT)
        job = Job.objects.create(**validated_data)
        return job

    def validate_primary_customer(self, value):
        tenant = self.context["request"].user.tenant
        if value.tenant_id != tenant.id:
            raise serializers.ValidationError("Party must belong to your tenant.")
        return value

    def validate_shipper(self, value):
        if value is None:
            return value
        tenant = self.context["request"].user.tenant
        if value.tenant_id != tenant.id:
            raise serializers.ValidationError("Party must belong to your tenant.")
        return value

    def validate_consignee(self, value):
        if value is None:
            return value
        tenant = self.context["request"].user.tenant
        if value.tenant_id != tenant.id:
            raise serializers.ValidationError("Party must belong to your tenant.")
        return value

    def validate_branch(self, value):
        if value is None:
            return value
        tenant = self.context["request"].user.tenant
        if value.tenant_id != tenant.id:
            raise serializers.ValidationError("Branch must belong to your tenant.")
        return value

    def validate_salesperson(self, value):
        if value is None:
            return value
        tenant = self.context["request"].user.tenant
        if getattr(value, "tenant_id", None) != tenant.id:
            raise serializers.ValidationError("Salesperson must belong to your tenant.")
        return value


class JobStatusTransitionSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=JobStatus.choices)
    note = serializers.CharField(required=False, allow_blank=True, max_length=512)


class JobStatusHistorySerializer(serializers.ModelSerializer):
    changed_by_email = serializers.EmailField(source="changed_by.email", read_only=True)

    class Meta:
        model = JobStatusHistory
        fields = [
            "id",
            "from_status",
            "to_status",
            "changed_by",
            "changed_by_email",
            "note",
            "created_at",
        ]
        read_only_fields = fields
