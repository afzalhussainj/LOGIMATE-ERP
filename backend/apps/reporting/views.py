"""Reporting API views."""

from __future__ import annotations

from datetime import date

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import AccountingAuditLog
from apps.reporting.models import TenantAuditLog
from apps.reporting.permissions import ReportingReadPermission
from apps.reporting.services.dashboard import tenant_dashboard_summary
from apps.reporting.services.financial import (
    aging_receivables,
    balance_sheet,
    budget_variance_placeholder,
    exchange_gain_loss_report,
    outstanding_balances,
    profit_and_loss,
    cash_flow_basic,
)
from apps.reporting.services.integrity import unbalanced_posted_vouchers
from apps.reporting.services.operational import (
    container_summary,
    invoice_history_summary,
    job_status_report,
    shipment_status_summary,
    trucking_summary,
    warehouse_summary,
)


def _parse_date(qs, key: str) -> date | None:
    raw = qs.get(key)
    if not raw:
        return None
    return date.fromisoformat(raw)


def _optional_int(qs, key: str) -> int | None:
    raw = qs.get(key)
    if raw is None or raw == "":
        return None
    return int(raw)


class DashboardSummaryView(APIView):
    permission_classes = [IsAuthenticated, ReportingReadPermission]

    def get(self, request):
        branch_id = _optional_int(request.query_params, "branch")
        data = tenant_dashboard_summary(tenant_id=request.user.tenant_id, branch_id=branch_id)
        return Response(data)


class BalanceSheetReportView(APIView):
    permission_classes = [IsAuthenticated, ReportingReadPermission]

    def get(self, request):
        as_of = _parse_date(request.query_params, "as_of") or _parse_date(request.query_params, "date_to")
        if not as_of:
            return Response({"detail": "as_of or date_to is required (YYYY-MM-DD)."}, status=400)
        branch_id = _optional_int(request.query_params, "branch")
        return Response(balance_sheet(tenant_id=request.user.tenant_id, as_of=as_of, branch_id=branch_id))


class ProfitLossReportView(APIView):
    permission_classes = [IsAuthenticated, ReportingReadPermission]

    def get(self, request):
        df = _parse_date(request.query_params, "date_from")
        dt = _parse_date(request.query_params, "date_to")
        if not df or not dt:
            return Response({"detail": "date_from and date_to are required."}, status=400)
        branch_id = _optional_int(request.query_params, "branch")
        return Response(
            profit_and_loss(tenant_id=request.user.tenant_id, date_from=df, date_to=dt, branch_id=branch_id)
        )


class CashFlowReportView(APIView):
    permission_classes = [IsAuthenticated, ReportingReadPermission]

    def get(self, request):
        df = _parse_date(request.query_params, "date_from")
        dt = _parse_date(request.query_params, "date_to")
        if not df or not dt:
            return Response({"detail": "date_from and date_to are required."}, status=400)
        branch_id = _optional_int(request.query_params, "branch")
        return Response(
            cash_flow_basic(tenant_id=request.user.tenant_id, date_from=df, date_to=dt, branch_id=branch_id)
        )


class OutstandingReportView(APIView):
    permission_classes = [IsAuthenticated, ReportingReadPermission]

    def get(self, request):
        as_of = _parse_date(request.query_params, "as_of") or _parse_date(request.query_params, "date_to")
        if not as_of:
            return Response({"detail": "as_of or date_to is required."}, status=400)
        branch_id = _optional_int(request.query_params, "branch")
        party_id = _optional_int(request.query_params, "party") or _optional_int(request.query_params, "customer")
        return Response(
            outstanding_balances(
                tenant_id=request.user.tenant_id,
                as_of=as_of,
                branch_id=branch_id,
                party_id=party_id,
            )
        )


class AgingReportView(APIView):
    permission_classes = [IsAuthenticated, ReportingReadPermission]

    def get(self, request):
        as_of = _parse_date(request.query_params, "as_of") or date.today()
        customer_id = _optional_int(request.query_params, "customer") or _optional_int(
            request.query_params, "customer_party"
        )
        return Response(
            aging_receivables(tenant_id=request.user.tenant_id, as_of=as_of, customer_id=customer_id)
        )


class ExchangeGainLossReportView(APIView):
    permission_classes = [IsAuthenticated, ReportingReadPermission]

    def get(self, request):
        df = _parse_date(request.query_params, "date_from")
        dt = _parse_date(request.query_params, "date_to")
        if not df or not dt:
            return Response({"detail": "date_from and date_to are required."}, status=400)
        branch_id = _optional_int(request.query_params, "branch")
        return Response(
            exchange_gain_loss_report(
                tenant_id=request.user.tenant_id, date_from=df, date_to=dt, branch_id=branch_id
            )
        )


class BudgetVarianceReportView(APIView):
    permission_classes = [IsAuthenticated, ReportingReadPermission]

    def get(self, request):
        return Response(budget_variance_placeholder())


class JobStatusOperationalView(APIView):
    permission_classes = [IsAuthenticated, ReportingReadPermission]

    def get(self, request):
        df = _parse_date(request.query_params, "date_from")
        dt = _parse_date(request.query_params, "date_to")
        branch_id = _optional_int(request.query_params, "branch")
        module_type = request.query_params.get("module") or request.query_params.get("module_type")
        customer_id = _optional_int(request.query_params, "customer")
        return Response(
            job_status_report(
                tenant_id=request.user.tenant_id,
                date_from=df,
                date_to=dt,
                branch_id=branch_id,
                module_type=module_type,
                customer_id=customer_id,
            )
        )


class InvoiceHistoryOperationalView(APIView):
    permission_classes = [IsAuthenticated, ReportingReadPermission]

    def get(self, request):
        df = _parse_date(request.query_params, "date_from")
        dt = _parse_date(request.query_params, "date_to")
        branch_id = _optional_int(request.query_params, "branch")
        job_id = _optional_int(request.query_params, "job")
        customer_id = _optional_int(request.query_params, "customer")
        module_type = request.query_params.get("module") or request.query_params.get("module_type")
        return Response(
            invoice_history_summary(
                tenant_id=request.user.tenant_id,
                date_from=df,
                date_to=dt,
                branch_id=branch_id,
                job_id=job_id,
                customer_id=customer_id,
                module_type=module_type,
            )
        )


class ShipmentStatusOperationalView(APIView):
    permission_classes = [IsAuthenticated, ReportingReadPermission]

    def get(self, request):
        module = request.query_params.get("module")
        return Response(shipment_status_summary(tenant_id=request.user.tenant_id, module=module))


class ContainerOperationalView(APIView):
    permission_classes = [IsAuthenticated, ReportingReadPermission]

    def get(self, request):
        df = _parse_date(request.query_params, "date_from")
        dt = _parse_date(request.query_params, "date_to")
        return Response(container_summary(tenant_id=request.user.tenant_id, date_from=df, date_to=dt))


class TruckingOperationalView(APIView):
    permission_classes = [IsAuthenticated, ReportingReadPermission]

    def get(self, request):
        df = _parse_date(request.query_params, "date_from")
        dt = _parse_date(request.query_params, "date_to")
        driver_id = _optional_int(request.query_params, "driver")
        return Response(
            trucking_summary(tenant_id=request.user.tenant_id, date_from=df, date_to=dt, driver_id=driver_id)
        )


class WarehouseOperationalView(APIView):
    permission_classes = [IsAuthenticated, ReportingReadPermission]

    def get(self, request):
        return Response(warehouse_summary(tenant_id=request.user.tenant_id))


class UnifiedAuditTrailView(APIView):
    """Accounting audit log + generic tenant audit rows."""

    permission_classes = [IsAuthenticated, ReportingReadPermission]

    def get(self, request):
        tenant_id = request.user.tenant_id
        qs_acc = AccountingAuditLog.objects.filter(tenant_id=tenant_id).select_related("user")
        qs_t = TenantAuditLog.objects.filter(tenant_id=tenant_id).select_related("user")

        df = request.query_params.get("date_from")
        dt = request.query_params.get("date_to")
        if df:
            qs_acc = qs_acc.filter(created_at__date__gte=df)
            qs_t = qs_t.filter(created_at__date__gte=df)
        if dt:
            qs_acc = qs_acc.filter(created_at__date__lte=dt)
            qs_t = qs_t.filter(created_at__date__lte=dt)

        uid = _optional_int(request.query_params, "user")
        if uid:
            qs_acc = qs_acc.filter(user_id=uid)
            qs_t = qs_t.filter(user_id=uid)

        ot = request.query_params.get("object_type") or request.query_params.get("entity_type")
        if ot:
            qs_acc = qs_acc.filter(object_type=ot)

        mod = request.query_params.get("module")
        if mod:
            qs_t = qs_t.filter(module=mod)

        limit = min(_optional_int(request.query_params, "limit") or 200, 500)

        acc_rows = []
        for row in qs_acc.order_by("-created_at")[:limit]:
            acc_rows.append(
                {
                    "source": "accounting",
                    "id": row.id,
                    "created_at": row.created_at.isoformat() if row.created_at else None,
                    "user_id": row.user_id,
                    "action": row.action,
                    "object_type": row.object_type,
                    "object_id": row.object_id,
                    "payload": row.payload,
                }
            )

        t_rows = []
        for row in qs_t.order_by("-created_at")[:limit]:
            t_rows.append(
                {
                    "source": "tenant",
                    "id": row.id,
                    "created_at": row.created_at.isoformat() if row.created_at else None,
                    "user_id": row.user_id,
                    "action": row.action,
                    "module": row.module,
                    "entity_type": row.entity_type,
                    "entity_id": row.entity_id,
                    "summary": row.summary,
                    "payload_before": row.payload_before,
                    "payload_after": row.payload_after,
                }
            )

        combined = sorted(
            acc_rows + t_rows,
            key=lambda x: x.get("created_at") or "",
            reverse=True,
        )[:limit]

        return Response({"results": combined, "accounting_count": len(acc_rows), "tenant_count": len(t_rows)})


class UnbalancedVouchersView(APIView):
    permission_classes = [IsAuthenticated, ReportingReadPermission]

    def get(self, request):
        rows = unbalanced_posted_vouchers(tenant_id=request.user.tenant_id)
        return Response({"results": rows, "count": len(rows)})
