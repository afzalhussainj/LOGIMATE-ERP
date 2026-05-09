"""Warehouse serializers."""

from __future__ import annotations

from rest_framework import serializers

from apps.warehouse.models import (
    WarehouseAdjustment,
    WarehouseDamageLoss,
    WarehouseDocumentStatus,
    WarehouseInward,
    WarehouseInwardLine,
    WarehouseItem,
    WarehouseLocation,
    WarehouseMovement,
    WarehouseOutward,
    WarehouseOutwardLine,
    WarehouseStockBalance,
    WarehouseTransfer,
)
from apps.warehouse.services.job import create_warehouse_job
from apps.warehouse.services.numbers import generate_wh_document_no
from apps.warehouse.services.stock import next_item_sequence


class WarehouseLocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = WarehouseLocation
        fields = [
            "id",
            "location_code",
            "rack",
            "zone",
            "area",
            "is_active",
            "max_weight_kg",
            "max_cbm",
            "notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def create(self, validated_data):
        validated_data["tenant"] = self.context["request"].user.tenant
        return super().create(validated_data)


class WarehouseItemSerializer(serializers.ModelSerializer):
    job_no = serializers.CharField(source="job.job_no", read_only=True)

    class Meta:
        model = WarehouseItem
        fields = ["id", "tenant", "job", "job_no", "sequence_no", "description", "sku", "created_at", "updated_at"]
        read_only_fields = ["id", "tenant", "sequence_no", "job_no", "created_at", "updated_at"]

    def validate_job(self, value):
        tenant_id = self.context["request"].user.tenant_id
        if value.tenant_id != tenant_id:
            raise serializers.ValidationError("Job belongs to another tenant.")
        return value

    def create(self, validated_data):
        tenant = self.context["request"].user.tenant
        job = validated_data["job"]
        validated_data["tenant"] = tenant
        validated_data["sequence_no"] = next_item_sequence(tenant_id=tenant.pk, job_id=job.pk)
        return super().create(validated_data)


class WarehouseQuickJobSerializer(serializers.Serializer):
    """Optional helper — creates WH foundation job + customer linkage."""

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
        job = create_warehouse_job(tenant=tenant, branch=branch, primary_customer=cust)
        return job


class WarehouseStockBalanceSerializer(serializers.ModelSerializer):
    job_no = serializers.CharField(source="job.job_no", read_only=True)
    location_code = serializers.CharField(source="location.location_code", read_only=True)
    item_description = serializers.CharField(source="warehouse_item.description", read_only=True)

    class Meta:
        model = WarehouseStockBalance
        fields = [
            "id",
            "job",
            "job_no",
            "warehouse_item",
            "item_description",
            "location",
            "location_code",
            "quantity_total",
            "quantity_available",
            "quantity_remaining",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "job",
            "job_no",
            "warehouse_item",
            "item_description",
            "location",
            "location_code",
            "quantity_total",
            "quantity_available",
            "quantity_remaining",
            "updated_at",
        ]


class WarehouseMovementSerializer(serializers.ModelSerializer):
    kind_display = serializers.CharField(source="get_kind_display", read_only=True)

    class Meta:
        model = WarehouseMovement
        fields = [
            "id",
            "job",
            "warehouse_item",
            "kind",
            "kind_display",
            "quantity",
            "location_from",
            "location_to",
            "reference_kind",
            "reference_id",
            "notes",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "job",
            "warehouse_item",
            "kind",
            "kind_display",
            "quantity",
            "location_from",
            "location_to",
            "reference_kind",
            "reference_id",
            "notes",
            "created_at",
        ]


class WarehouseInwardLineSerializer(serializers.ModelSerializer):
    warehouse_item = serializers.PrimaryKeyRelatedField(queryset=WarehouseItem.objects.none(), required=False)
    description_create = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = WarehouseInwardLine
        fields = [
            "id",
            "warehouse_item",
            "description_create",
            "item_description_snapshot",
            "packages",
            "quantity",
            "weight_kg",
            "cbm",
            "location",
        ]
        read_only_fields = ["id"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        tenant = getattr(request.user, "tenant", None) if request else None
        if tenant:
            self.fields["warehouse_item"].queryset = WarehouseItem.objects.filter(tenant=tenant)
            self.fields["location"].queryset = WarehouseLocation.objects.filter(tenant=tenant)


class WarehouseInwardSerializer(serializers.ModelSerializer):
    lines = WarehouseInwardLineSerializer(many=True, min_length=1)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = WarehouseInward
        fields = [
            "id",
            "tenant",
            "job",
            "branch",
            "bill_reference",
            "inward_no",
            "inward_date",
            "status",
            "status_display",
            "notes",
            "posted_at",
            "posted_by",
            "lines",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "tenant", "inward_no", "status", "status_display", "posted_at", "posted_by", "created_at", "updated_at"]

    def validate_job(self, value):
        t = self.context["request"].user.tenant_id
        if value.tenant_id != t:
            raise serializers.ValidationError("Invalid job tenant.")
        return value

    def create(self, validated_data):
        lines_data = validated_data.pop("lines")
        request = self.context["request"]
        tenant = request.user.tenant
        job = validated_data["job"]
        year = validated_data["inward_date"].year
        inward_no = generate_wh_document_no(tenant=tenant, kind="inward", ref_year=year)

        inward = WarehouseInward.objects.create(
            tenant=tenant,
            inward_no=inward_no,
            status=WarehouseDocumentStatus.DRAFT,
            **validated_data,
        )

        for row in lines_data:
            row = dict(row)
            desc_create = (row.pop("description_create", "") or "").strip()
            item = row.pop("warehouse_item", None)
            if item is None:
                if not desc_create:
                    raise serializers.ValidationError({"lines": "Each line needs warehouse_item or description_create."})
                seq = next_item_sequence(tenant_id=tenant.pk, job_id=job.pk)
                item = WarehouseItem.objects.create(
                    tenant=tenant,
                    job=job,
                    sequence_no=seq,
                    description=desc_create[:512],
                    sku="",
                )
            else:
                if item.job_id != job.pk:
                    raise serializers.ValidationError({"lines": "Item job mismatch."})
                desc_create = item.description

            WarehouseInwardLine.objects.create(
                inward=inward,
                warehouse_item=item,
                item_description_snapshot=(row.pop("item_description_snapshot", "") or desc_create)[:512],
                **row,
            )

        return inward

    def update(self, instance, validated_data):
        if instance.status == WarehouseDocumentStatus.POSTED:
            raise serializers.ValidationError({"status": "Posted inwards cannot be edited."})
        lines_data = validated_data.pop("lines", None)
        instance = super().update(instance, validated_data)
        if lines_data is not None:
            instance.lines.all().delete()
            job = instance.job
            tenant = instance.tenant
            for row in lines_data:
                row = dict(row)
                desc_create = (row.pop("description_create", "") or "").strip()
                item = row.pop("warehouse_item", None)
                if item is None:
                    if not desc_create:
                        raise serializers.ValidationError({"lines": "Each line needs warehouse_item or description_create."})
                    seq = next_item_sequence(tenant_id=tenant.pk, job_id=job.pk)
                    item = WarehouseItem.objects.create(
                        tenant=tenant,
                        job=job,
                        sequence_no=seq,
                        description=desc_create[:512],
                        sku="",
                    )
                else:
                    desc_create = item.description
                WarehouseInwardLine.objects.create(
                    inward=instance,
                    warehouse_item=item,
                    item_description_snapshot=(row.pop("item_description_snapshot", "") or desc_create)[:512],
                    **row,
                )
        return instance


class WarehouseOutwardLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = WarehouseOutwardLine
        fields = ["id", "warehouse_item", "location", "quantity"]
        read_only_fields = ["id"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        tenant = getattr(request.user, "tenant", None) if request else None
        if tenant:
            self.fields["warehouse_item"].queryset = WarehouseItem.objects.filter(tenant=tenant)
            self.fields["location"].queryset = WarehouseLocation.objects.filter(tenant=tenant)


class WarehouseOutwardSerializer(serializers.ModelSerializer):
    lines = WarehouseOutwardLineSerializer(many=True, min_length=1)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = WarehouseOutward
        fields = [
            "id",
            "tenant",
            "job",
            "outward_no",
            "outward_date",
            "status",
            "status_display",
            "notes",
            "posted_at",
            "posted_by",
            "lines",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "tenant", "outward_no", "status", "status_display", "posted_at", "posted_by", "created_at", "updated_at"]

    def validate_job(self, value):
        if value.tenant_id != self.context["request"].user.tenant_id:
            raise serializers.ValidationError("Invalid job tenant.")
        return value

    def create(self, validated_data):
        lines_data = validated_data.pop("lines")
        request = self.context["request"]
        tenant = request.user.tenant
        year = validated_data["outward_date"].year
        outward_no = generate_wh_document_no(tenant=tenant, kind="outward", ref_year=year)
        outward = WarehouseOutward.objects.create(
            tenant=tenant,
            outward_no=outward_no,
            status=WarehouseDocumentStatus.DRAFT,
            **validated_data,
        )
        for row in lines_data:
            WarehouseOutwardLine.objects.create(outward=outward, **dict(row))
        return outward

    def update(self, instance, validated_data):
        if instance.status == WarehouseDocumentStatus.POSTED:
            raise serializers.ValidationError({"status": "Posted outwards cannot be edited."})
        lines_data = validated_data.pop("lines", None)
        instance = super().update(instance, validated_data)
        if lines_data is not None:
            instance.lines.all().delete()
            for row in lines_data:
                WarehouseOutwardLine.objects.create(outward=instance, **dict(row))
        return instance


class WarehouseTransferSerializer(serializers.ModelSerializer):
    class Meta:
        model = WarehouseTransfer
        fields = [
            "id",
            "tenant",
            "job",
            "warehouse_item",
            "from_location",
            "to_location",
            "quantity",
            "transfer_date",
            "reference_no",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "tenant", "created_at", "updated_at"]

    def validate(self, attrs):
        job = attrs.get("job") or getattr(self.instance, "job", None)
        item = attrs.get("warehouse_item") or getattr(self.instance, "warehouse_item", None)
        fl = attrs.get("from_location") or getattr(self.instance, "from_location", None)
        tl = attrs.get("to_location") or getattr(self.instance, "to_location", None)
        tenant_id = self.context["request"].user.tenant_id
        for obj, label in (
            (job, "job"),
            (item, "warehouse_item"),
            (fl, "from_location"),
            (tl, "to_location"),
        ):
            if obj and getattr(obj, "tenant_id", None) != tenant_id:
                raise serializers.ValidationError({label: "Must belong to tenant."})
        if job and item and item.job_id != job.pk:
            raise serializers.ValidationError({"warehouse_item": "Item must belong to job."})
        return attrs

    def create(self, validated_data):
        validated_data["tenant"] = self.context["request"].user.tenant
        return super().create(validated_data)


class WarehouseDamageLossSerializer(serializers.ModelSerializer):
    class Meta:
        model = WarehouseDamageLoss
        fields = [
            "id",
            "tenant",
            "job",
            "warehouse_item",
            "location",
            "kind",
            "quantity",
            "remarks",
            "recorded_date",
            "recorded_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "tenant", "recorded_by", "created_at", "updated_at"]

    def validate(self, attrs):
        tenant_id = self.context["request"].user.tenant_id
        job = attrs.get("job")
        item = attrs.get("warehouse_item")
        loc = attrs.get("location")
        if job and job.tenant_id != tenant_id:
            raise serializers.ValidationError({"job": "Invalid tenant."})
        if item and item.tenant_id != tenant_id:
            raise serializers.ValidationError({"warehouse_item": "Invalid tenant."})
        if loc and loc.tenant_id != tenant_id:
            raise serializers.ValidationError({"location": "Invalid tenant."})
        if job and item and item.job_id != job.pk:
            raise serializers.ValidationError({"warehouse_item": "Item must belong to job."})
        return attrs

    def create(self, validated_data):
        validated_data["tenant"] = self.context["request"].user.tenant
        return super().create(validated_data)


class WarehouseAdjustmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = WarehouseAdjustment
        fields = [
            "id",
            "tenant",
            "job",
            "warehouse_item",
            "location",
            "direction",
            "quantity",
            "reason",
            "adjustment_date",
            "created_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "tenant", "created_by", "created_at", "updated_at"]

    def validate(self, attrs):
        tenant_id = self.context["request"].user.tenant_id
        job = attrs.get("job")
        item = attrs.get("warehouse_item")
        loc = attrs.get("location")
        if job and job.tenant_id != tenant_id:
            raise serializers.ValidationError({"job": "Invalid tenant."})
        if item and item.tenant_id != tenant_id:
            raise serializers.ValidationError({"warehouse_item": "Invalid tenant."})
        if loc and loc.tenant_id != tenant_id:
            raise serializers.ValidationError({"location": "Invalid tenant."})
        if job and item and item.job_id != job.pk:
            raise serializers.ValidationError({"warehouse_item": "Item must belong to job."})
        return attrs

    def create(self, validated_data):
        validated_data["tenant"] = self.context["request"].user.tenant
        return super().create(validated_data)
