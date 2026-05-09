"""Serializers for accounting APIs."""

from __future__ import annotations

from decimal import Decimal

from django.db import transaction
from rest_framework import serializers

from apps.accounts.models import (
    Account,
    AccountingAuditAction,
    AccountingAuditLog,
    AccountingConfig,
    AccountType,
    Cheque,
    Voucher,
    VoucherLine,
    VoucherStatus,
)
from apps.accounts.services.voucher_number import generate_voucher_no


class AccountingConfigSerializer(serializers.ModelSerializer):
    tenant = serializers.PrimaryKeyRelatedField(read_only=True)
    base_currency_code = serializers.CharField(source="base_currency.code", read_only=True)

    class Meta:
        model = AccountingConfig
        fields = [
            "tenant",
            "base_currency",
            "base_currency_code",
            "transaction_lock_date",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["tenant", "base_currency_code", "created_at", "updated_at"]

    def validate_base_currency(self, value):
        tenant = self.context["request"].user.tenant
        if value.tenant_id != tenant.id:
            raise serializers.ValidationError("Currency must belong to your tenant.")
        return value

    def create(self, validated_data):
        validated_data["tenant"] = self.context["request"].user.tenant
        return super().create(validated_data)

    def update(self, instance, validated_data):
        log_user = self.context["request"].user
        inst = super().update(instance, validated_data)
        AccountingAuditLog.objects.create(
            tenant_id=inst.tenant_id,
            user=log_user,
            action=AccountingAuditAction.CONFIG_UPDATED,
            object_type="accounting_config",
            object_id=inst.tenant_id,
            payload={"transaction_lock_date": str(inst.transaction_lock_date)},
        )
        return inst


class AccountSerializer(serializers.ModelSerializer):
    currency_code = serializers.CharField(source="currency.code", read_only=True)
    children_count = serializers.SerializerMethodField()

    class Meta:
        model = Account
        fields = [
            "id",
            "branch",
            "parent",
            "account_type",
            "code",
            "name",
            "currency",
            "currency_code",
            "report_category",
            "linked_party",
            "is_active",
            "is_locked",
            "children_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "currency_code", "children_count", "created_at", "updated_at"]

    def get_children_count(self, obj):
        return obj.children.filter(is_active=True).count()

    def validate(self, attrs):
        request = self.context.get("request")
        tenant = request.user.tenant if request else None
        if tenant:
            parent = attrs.get("parent") or getattr(self.instance, "parent", None)
            if parent and parent.tenant_id != tenant.id:
                raise serializers.ValidationError({"parent": "Invalid parent."})
            cur = attrs.get("currency") or getattr(self.instance, "currency", None)
            if cur and cur.tenant_id != tenant.id:
                raise serializers.ValidationError({"currency": "Invalid currency."})
            br = attrs.get("branch")
            if br and br.tenant_id != tenant.id:
                raise serializers.ValidationError({"branch": "Invalid branch."})
            lp = attrs.get("linked_party")
            if lp and lp.tenant_id != tenant.id:
                raise serializers.ValidationError({"linked_party": "Invalid party."})
        return attrs

    def create(self, validated_data):
        validated_data["tenant"] = self.context["request"].user.tenant
        return super().create(validated_data)


class AccountMappingSerializer(serializers.ModelSerializer):
    """Report mapping updates for an existing account."""

    class Meta:
        model = Account
        fields = ["report_category", "linked_party"]

    def validate_linked_party(self, value):
        if value is None:
            return value
        tenant = self.context["request"].user.tenant
        if value.tenant_id != tenant.id:
            raise serializers.ValidationError("Invalid party.")
        return value


class VoucherLineSerializer(serializers.ModelSerializer):
    account_code = serializers.CharField(source="account.code", read_only=True)
    line_no = serializers.IntegerField(required=False, min_value=1)

    class Meta:
        model = VoucherLine
        fields = [
            "id",
            "line_no",
            "account",
            "account_code",
            "party",
            "job",
            "currency",
            "exchange_rate",
            "debit",
            "credit",
            "amount_base_debit",
            "amount_base_credit",
        ]
        read_only_fields = ["id", "account_code", "amount_base_debit", "amount_base_credit"]

    def validate(self, attrs):
        voucher = self.context.get("voucher")
        tenant_id = voucher.tenant_id if voucher else self.context["request"].user.tenant_id
        acct = attrs.get("account") or getattr(self.instance, "account", None)
        cur = attrs.get("currency") or getattr(self.instance, "currency", None)
        party = attrs.get("party")
        job = attrs.get("job")
        if acct and acct.tenant_id != tenant_id:
            raise serializers.ValidationError({"account": "Invalid account."})
        if cur and cur.tenant_id != tenant_id:
            raise serializers.ValidationError({"currency": "Invalid currency."})
        if party is not None and party.tenant_id != tenant_id:
            raise serializers.ValidationError({"party": "Invalid party."})
        if job is not None and job.tenant_id != tenant_id:
            raise serializers.ValidationError({"job": "Invalid job."})
        debit = attrs.get("debit")
        credit = attrs.get("credit")
        if self.instance:
            if debit is None:
                debit = self.instance.debit
            if credit is None:
                credit = self.instance.credit
        debit = debit or Decimal("0")
        credit = credit or Decimal("0")
        if debit > 0 and credit > 0:
            raise serializers.ValidationError("Line cannot have both debit and credit.")
        return attrs


class VoucherSerializer(serializers.ModelSerializer):
    lines = VoucherLineSerializer(many=True, min_length=1)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Voucher
        fields = [
            "id",
            "branch",
            "voucher_type",
            "voucher_no",
            "voucher_date",
            "reference_no",
            "narration",
            "status",
            "status_display",
            "reversed_from",
            "posted_at",
            "lines",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "voucher_no",
            "status",
            "status_display",
            "reversed_from",
            "posted_at",
            "created_at",
            "updated_at",
        ]

    def _validate_lines_exchange_rates(self, tenant, lines: list) -> None:
        cfg = AccountingConfig.objects.filter(tenant_id=tenant.id).first()
        if not cfg:
            return
        base_id = cfg.base_currency_id
        for idx, row in enumerate(lines, start=1):
            currency = row["currency"]
            er = row["exchange_rate"]
            cid = currency.pk if hasattr(currency, "pk") else currency
            ln = row.get("line_no") or idx
            if cid == base_id:
                if er != Decimal("1"):
                    raise serializers.ValidationError(
                        {"lines": f"Line {ln}: exchange rate must be 1 for base currency."},
                    )
            elif er is None or er <= 0:
                raise serializers.ValidationError(
                    {"lines": f"Line {ln}: exchange rate must be positive for foreign currency."},
                )

    def validate(self, attrs):
        tenant = self.context["request"].user.tenant
        br = attrs.get("branch") or getattr(self.instance, "branch", None)
        if br and br.tenant_id != tenant.id:
            raise serializers.ValidationError({"branch": "Invalid branch."})
        lines = attrs.get("lines")
        if lines is not None:
            self._validate_lines_exchange_rates(tenant, lines)
        return attrs

    def create(self, validated_data):
        lines_data = validated_data.pop("lines")
        request = self.context["request"]
        tenant = request.user.tenant

        with transaction.atomic():
            voucher = Voucher.objects.create(
                **validated_data,
                tenant=tenant,
                voucher_no=generate_voucher_no(
                    tenant=tenant,
                    voucher_type=validated_data["voucher_type"],
                    ref_date=validated_data["voucher_date"],
                ),
                status=VoucherStatus.DRAFT,
            )
            for i, row in enumerate(lines_data, start=1):
                row = dict(row)
                row.setdefault("line_no", i)
                VoucherLine.objects.create(voucher=voucher, **row)

            AccountingAuditLog.objects.create(
                tenant_id=tenant.id,
                user=request.user,
                action=AccountingAuditAction.VOUCHER_CREATED,
                object_type="voucher",
                object_id=voucher.pk,
                payload={"voucher_no": voucher.voucher_no},
            )

        return voucher

    def update(self, instance, validated_data):
        if instance.status != VoucherStatus.DRAFT:
            raise serializers.ValidationError({"status": "Only draft vouchers can be edited."})

        lines_data = validated_data.pop("lines", None)
        request = self.context["request"]

        with transaction.atomic():
            instance = super().update(instance, validated_data)
            if lines_data is not None:
                instance.lines.all().delete()
                for i, row in enumerate(lines_data, start=1):
                    row = dict(row)
                    row.setdefault("line_no", i)
                    VoucherLine.objects.create(voucher=instance, **row)

            AccountingAuditLog.objects.create(
                tenant_id=instance.tenant_id,
                user=request.user,
                action=AccountingAuditAction.VOUCHER_UPDATED,
                object_type="voucher",
                object_id=instance.pk,
                payload={"voucher_no": instance.voucher_no},
            )

        return instance


class ChequeSerializer(serializers.ModelSerializer):
    bank_account_code = serializers.CharField(source="bank_account.code", read_only=True)

    class Meta:
        model = Cheque
        fields = [
            "id",
            "cheque_no",
            "bank_account",
            "bank_account_code",
            "issue_date",
            "status",
            "amount",
            "voucher",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "bank_account_code", "created_at", "updated_at"]

    def validate_bank_account(self, value):
        tenant = self.context["request"].user.tenant
        if value.tenant_id != tenant.id:
            raise serializers.ValidationError("Invalid bank account.")
        if value.account_type != AccountType.ASSET:
            raise serializers.ValidationError("Bank account must be an asset account.")
        return value

    def validate_voucher(self, value):
        if value is None:
            return value
        tenant = self.context["request"].user.tenant
        if value.tenant_id != tenant.id:
            raise serializers.ValidationError("Invalid voucher.")
        return value

    def create(self, validated_data):
        validated_data["tenant"] = self.context["request"].user.tenant
        ch = super().create(validated_data)
        AccountingAuditLog.objects.create(
            tenant_id=ch.tenant_id,
            user=self.context["request"].user,
            action=AccountingAuditAction.CHEQUE_CREATED,
            object_type="cheque",
            object_id=ch.pk,
            payload={"cheque_no": ch.cheque_no},
        )
        return ch


class ReverseVoucherSerializer(serializers.Serializer):
    narration = serializers.CharField(required=False, allow_blank=True, max_length=1024)


class AccountingAuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AccountingAuditLog
        fields = ["id", "user", "action", "object_type", "object_id", "payload", "created_at"]
        read_only_fields = fields
