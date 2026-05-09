"""Trucking serializers."""

from __future__ import annotations

from datetime import date

from rest_framework import serializers

from apps.foundation.models import Job, Party
from apps.trucking.models import (
    TruckingContainer,
    TruckingDeliveryConfirmation,
    TruckingDriver,
    TruckingTrip,
    TruckingTripStatus,
    TruckingTripStatusHistory,
    TruckingVehicle,
)
from apps.trucking.services.job import create_trucking_job
from apps.trucking.services.numbers import generate_trip_no


class TruckingVehicleSerializer(serializers.ModelSerializer):
    class Meta:
        model = TruckingVehicle
        fields = ["id", "truck_no", "vehicle_type", "is_active", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

    def create(self, validated_data):
        validated_data["tenant"] = self.context["request"].user.tenant
        return super().create(validated_data)


class TruckingDriverSerializer(serializers.ModelSerializer):
    class Meta:
        model = TruckingDriver
        fields = ["id", "full_name", "phone", "is_active", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

    def create(self, validated_data):
        validated_data["tenant"] = self.context["request"].user.tenant
        return super().create(validated_data)


class TruckingContainerSerializer(serializers.ModelSerializer):
    job_no = serializers.CharField(source="job.job_no", read_only=True)

    class Meta:
        model = TruckingContainer
        fields = [
            "id",
            "tenant",
            "job",
            "job_no",
            "container_no",
            "sea_import_container",
            "sea_export_container",
            "notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "tenant", "job_no", "created_at", "updated_at"]

    def validate_job(self, value):
        t = self.context["request"].user.tenant_id
        if value.tenant_id != t:
            raise serializers.ValidationError("Job belongs to another tenant.")
        return value

    def create(self, validated_data):
        validated_data["tenant"] = self.context["request"].user.tenant
        return super().create(validated_data)


class TruckingTripStatusHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = TruckingTripStatusHistory
        fields = ["id", "from_status", "to_status", "note", "changed_by", "created_at"]
        read_only_fields = fields


class TruckingDeliveryConfirmationSerializer(serializers.ModelSerializer):
    class Meta:
        model = TruckingDeliveryConfirmation
        fields = ["id", "trip", "receiver_name", "remarks", "signature_reference", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_trip(self, value):
        tenant_id = self.context["request"].user.tenant_id
        if value.tenant_id != tenant_id:
            raise serializers.ValidationError("Trip belongs to another tenant.")
        return value

    def create(self, validated_data):
        return super().create(validated_data)


class TruckingTripSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    job = serializers.IntegerField(source="trucking_container.job_id", read_only=True)
    job_no = serializers.CharField(source="trucking_container.job.job_no", read_only=True)
    container_no = serializers.CharField(source="trucking_container.container_no", read_only=True)
    status_history = serializers.SerializerMethodField()

    class Meta:
        model = TruckingTrip
        fields = [
            "id",
            "tenant",
            "trucking_container",
            "trip_no",
            "job",
            "job_no",
            "container_no",
            "customer_party",
            "vehicle",
            "driver",
            "pickup_location",
            "delivery_location",
            "from_location_code",
            "to_location_code",
            "distance_km",
            "planned_dispatch_at",
            "actual_dispatch_at",
            "planned_delivery_at",
            "actual_delivery_at",
            "status",
            "status_display",
            "notes",
            "status_history",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "tenant",
            "trip_no",
            "job",
            "job_no",
            "container_no",
            "status_history",
            "created_at",
            "updated_at",
        ]

    def get_status_history(self, obj):
        if not self.context.get("include_history"):
            return []
        qs = obj.status_history.order_by("-created_at")[:200]
        return TruckingTripStatusHistorySerializer(qs, many=True).data

    def validate_trucking_container(self, value):
        tenant_id = self.context["request"].user.tenant_id
        if value.tenant_id != tenant_id:
            raise serializers.ValidationError("Invalid container row.")
        return value

    def validate(self, attrs):
        req = self.context["request"]
        tenant_id = req.user.tenant_id
        cust = attrs.get("customer_party") or getattr(self.instance, "customer_party", None)
        tc = attrs.get("trucking_container") or getattr(self.instance, "trucking_container", None)
        if cust and tc:
            job = tc.job
            if cust.tenant_id != tenant_id:
                raise serializers.ValidationError({"customer_party": "Invalid tenant."})
            if job.primary_customer_id != cust.pk:
                raise serializers.ValidationError({"customer_party": "Must match the job primary customer."})
        v = attrs.get("vehicle") or getattr(self.instance, "vehicle", None)
        d = attrs.get("driver") or getattr(self.instance, "driver", None)
        if v and v.tenant_id != tenant_id:
            raise serializers.ValidationError({"vehicle": "Invalid tenant."})
        if d and d.tenant_id != tenant_id:
            raise serializers.ValidationError({"driver": "Invalid tenant."})
        return attrs

    def create(self, validated_data):
        request = self.context["request"]
        tenant = request.user.tenant
        tc = validated_data["trucking_container"]
        planned = validated_data.get("planned_dispatch_at")
        year = planned.year if planned else date.today().year
        validated_data["tenant"] = tenant
        validated_data["trip_no"] = generate_trip_no(tenant=tenant, ref_year=year)
        validated_data.setdefault("status", TruckingTripStatus.ASSIGNED)
        return super().create(validated_data)


class TruckingTripTransitionSerializer(serializers.Serializer):
    to_status = serializers.ChoiceField(choices=TruckingTripStatus.choices)
    note = serializers.CharField(required=False, allow_blank=True, default="")


class TruckingQuickJobSerializer(serializers.Serializer):
    primary_customer = serializers.IntegerField()
    branch = serializers.IntegerField(required=False, allow_null=True)

    def save(self):
        request = self.context["request"]
        tenant = request.user.tenant
        from apps.foundation.models import Branch, Party

        cust = Party.objects.get(pk=self.validated_data["primary_customer"], tenant=tenant)
        branch = None
        bid = self.validated_data.get("branch")
        if bid:
            branch = Branch.objects.get(pk=bid, tenant=tenant)
        return create_trucking_job(tenant=tenant, branch=branch, primary_customer=cust)
