"""
Tests for Phase 19: Read-only action executors.

All tests use the executor classes directly or via the AgentEngine pipeline
with MockAIProvider.  No real AI API key is required.

Scenarios:
  1.  get_job_summary — data shape (job_card type, correct fields)
  2.  get_job_summary — job not found
  3.  get_job_profitability — zero revenue when no invoices
  4.  get_job_profitability — job not found
  5.  generate_job_status_report — counts jobs by status
  6.  generate_invoice_history_report — party not found
  7.  generate_outstanding_statement — party not found
  8.  generate_outstanding_statement — party found but no posted invoices
  9.  generate_warehouse_stock_report — no rows
  10. generate_trucking_trip_report — no rows
  11. tenant isolation — job in tenant2 not visible from tenant1
  12. engine routes through Phase 19 executor (smoke test)
  13. engine returns PERMISSION_DENIED for read action without permission
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from apps.chatbot.actions.read_executors import (
    GenerateInvoiceHistoryReportExecutor,
    GenerateJobStatusReportExecutor,
    GenerateOutstandingStatementExecutor,
    GenerateTruckingTripReportExecutor,
    GenerateWarehouseStockReportExecutor,
    GetJobProfitabilityExecutor,
    GetJobSummaryExecutor,
)
from apps.chatbot.agent_engine import AgentEngine
from apps.chatbot.ai_provider import IntentResult, MockAIProvider
from apps.chatbot.models import ChatbotConversation, MessageState
from apps.foundation.models import Currency, Job, JobModuleType, JobStatus, Party, TradeDirection
from apps.members.models import User
from apps.rbac.models import Permission, Role, RolePermission, UserRole
from apps.tenants.models import Tenant


# ── Shared fixtures ───────────────────────────────────────────────────── #


@pytest.fixture
def tenant(db):
    return Tenant.objects.create(
        name="ExecutorTest",
        slug="executor-test",
        is_active=True,
        contact_email="exec@test.com",
    )


@pytest.fixture
def owner(db, tenant):
    return User.objects.create_user(
        email="owner@exec.test",
        username="exec_owner",
        password="pass",
        account_type="TENANT_OWNER",
        tenant=tenant,
    )


@pytest.fixture
def curr(db, tenant):
    return Currency.objects.create(tenant=tenant, code="USD", name="US Dollar", decimal_places=2)


@pytest.fixture
def customer(db, tenant, curr):
    return Party.objects.create(
        tenant=tenant,
        code="C-EX",
        display_name="Exec Test Customer",
        party_role_keys=["customer"],
        currency=curr,
    )


@pytest.fixture
def job(db, tenant, customer):
    return Job.objects.create(
        tenant=tenant,
        job_no="J-EX-001",
        module_type=JobModuleType.AIR_IMPORT,
        status=JobStatus.OPEN,
        direction=TradeDirection.IMPORT,
        primary_customer=customer,
    )


# ── 1. get_job_summary — data shape ──────────────────────────────────── #


@pytest.mark.django_db
def test_get_job_summary_returns_job_card(owner, tenant, job):
    executor = GetJobSummaryExecutor(owner, tenant)
    result = executor.execute({"job_no": "J-EX-001"})

    assert "reply" in result
    assert "data" in result
    data = result["data"]
    assert data["type"] == "job_card"
    assert data["job_no"] == "J-EX-001"
    assert data["module_type"] == JobModuleType.AIR_IMPORT
    assert data["status"] == JobStatus.OPEN
    assert data["customer"] == "Exec Test Customer"
    assert "J-EX-001" in result["reply"]


# ── 2. get_job_summary — not found ───────────────────────────────────── #


@pytest.mark.django_db
def test_get_job_summary_not_found(owner, tenant):
    executor = GetJobSummaryExecutor(owner, tenant)
    result = executor.execute({"job_no": "J-GHOST-999"})

    assert "data" not in result or result.get("data") is None
    assert "not found" in result["reply"].lower()


# ── 3. get_job_profitability — zero when no invoices ─────────────────── #


@pytest.mark.django_db
def test_get_job_profitability_zero_when_no_invoices(owner, tenant, job):
    executor = GetJobProfitabilityExecutor(owner, tenant)
    result = executor.execute({"job_no": "J-EX-001"})

    assert "data" in result
    data = result["data"]
    assert data["type"] == "profitability_summary"
    assert Decimal(data["revenue"]) == Decimal("0.00")
    assert Decimal(data["cost"]) == Decimal("0.00")
    assert Decimal(data["gross_profit"]) == Decimal("0.00")
    assert data["margin_pct"] == 0.0


# ── 4. get_job_profitability — job not found ──────────────────────────── #


@pytest.mark.django_db
def test_get_job_profitability_not_found(owner, tenant):
    executor = GetJobProfitabilityExecutor(owner, tenant)
    result = executor.execute({"job_no": "J-GHOST-999"})

    assert "not found" in result["reply"].lower()


# ── 5. generate_job_status_report — counts by status ─────────────────── #


@pytest.mark.django_db
def test_generate_job_status_report_counts_by_status(owner, tenant, customer):
    Job.objects.create(
        tenant=tenant, job_no="J-ST-001", module_type=JobModuleType.AIR_IMPORT,
        status=JobStatus.OPEN, direction=TradeDirection.IMPORT, primary_customer=customer,
    )
    Job.objects.create(
        tenant=tenant, job_no="J-ST-002", module_type=JobModuleType.AIR_IMPORT,
        status=JobStatus.OPEN, direction=TradeDirection.IMPORT, primary_customer=customer,
    )
    Job.objects.create(
        tenant=tenant, job_no="J-ST-003", module_type=JobModuleType.AIR_IMPORT,
        status=JobStatus.COMPLETED, direction=TradeDirection.IMPORT, primary_customer=customer,
    )

    executor = GenerateJobStatusReportExecutor(owner, tenant)
    result = executor.execute({})

    assert "data" in result
    data = result["data"]
    assert data["type"] == "table"
    by_status = data["by_status"]
    assert by_status.get(JobStatus.OPEN, 0) >= 2
    assert by_status.get(JobStatus.COMPLETED, 0) >= 1


# ── 6. generate_invoice_history_report — party not found ─────────────── #


@pytest.mark.django_db
def test_generate_invoice_history_report_party_not_found(owner, tenant):
    executor = GenerateInvoiceHistoryReportExecutor(owner, tenant)
    result = executor.execute({"party_name": "Ghost Party XYZ"})

    assert "not found" in result["reply"].lower()


# ── 7. generate_outstanding_statement — party not found ──────────────── #


@pytest.mark.django_db
def test_generate_outstanding_statement_party_not_found(owner, tenant):
    executor = GenerateOutstandingStatementExecutor(owner, tenant)
    result = executor.execute({"party_name": "Nobody Inc"})

    assert "not found" in result["reply"].lower()


# ── 8. generate_outstanding_statement — party found, no invoices ──────── #


@pytest.mark.django_db
def test_generate_outstanding_statement_no_posted_invoices(owner, tenant, customer):
    executor = GenerateOutstandingStatementExecutor(owner, tenant)
    result = executor.execute({"party_name": "Exec Test Customer"})

    assert "data" in result
    data = result["data"]
    assert data["type"] == "outstanding_statement"
    assert data["party_name"] == "Exec Test Customer"
    assert data["balances"] == []
    assert data["invoice_count"] == 0


# ── 9. generate_warehouse_stock_report — empty ────────────────────────── #


@pytest.mark.django_db
def test_generate_warehouse_stock_report_empty(owner, tenant):
    executor = GenerateWarehouseStockReportExecutor(owner, tenant)
    result = executor.execute({})

    assert "data" in result
    data = result["data"]
    assert data["type"] == "table"
    assert data["rows"] == []
    assert data["total"] == 0


# ── 10. generate_trucking_trip_report — empty ─────────────────────────── #


@pytest.mark.django_db
def test_generate_trucking_trip_report_empty(owner, tenant):
    executor = GenerateTruckingTripReportExecutor(owner, tenant)
    result = executor.execute({})

    assert "data" in result
    data = result["data"]
    assert data["type"] == "table"
    assert data["rows"] == []
    assert data["total"] == 0


# ── 11. Tenant isolation ───────────────────────────────────────────────── #


@pytest.mark.django_db
def test_tenant_isolation_job_not_visible_across_tenants(db, owner, tenant):
    tenant2 = Tenant.objects.create(
        name="Other Tenant",
        slug="other-tenant",
        is_active=True,
        contact_email="other@test.com",
    )
    curr2 = Currency.objects.create(tenant=tenant2, code="USD", name="US Dollar", decimal_places=2)
    cust2 = Party.objects.create(
        tenant=tenant2, code="C-T2", display_name="T2 Customer",
        party_role_keys=["customer"], currency=curr2,
    )
    Job.objects.create(
        tenant=tenant2, job_no="J-T2-001", module_type=JobModuleType.AIR_IMPORT,
        status=JobStatus.OPEN, direction=TradeDirection.IMPORT, primary_customer=cust2,
    )

    # tenant1 executor cannot see tenant2 job
    executor = GetJobSummaryExecutor(owner, tenant)
    result = executor.execute({"job_no": "J-T2-001"})

    assert "not found" in result["reply"].lower()


# ── 12. Engine routes through Phase 19 executor (smoke test) ─────────── #


@pytest.mark.django_db
def test_engine_routes_get_job_summary_through_executor(owner, tenant, job):
    mock = MockAIProvider(
        default=IntentResult(
            action_key="get_job_summary",
            confidence=0.95,
            extracted_payload={"job_no": "J-EX-001"},
            user_friendly_summary="Here is the job summary.",
            clarification_question=None,
            raw_response="{}",
        )
    )
    conv = ChatbotConversation.objects.create(
        tenant=tenant, user=owner, title="exec smoke test"
    )
    engine = AgentEngine(owner, tenant, provider=mock)
    result = engine.process_message(conv, "show me job J-EX-001")

    assert result["state"] == MessageState.COMPLETED
    assert "J-EX-001" in result["reply"]
    assert result.get("data", {}).get("type") == "job_card"


# ── 13. Engine PERMISSION_DENIED for read action ──────────────────────── #


@pytest.mark.django_db
def test_engine_permission_denied_for_read_action(db, tenant):
    """A TENANT_USER without foundation.jobs.read gets PERMISSION_DENIED."""
    user = User.objects.create_user(
        email="noperm@exec.test",
        username="noperm_user",
        password="pass",
        account_type="TENANT_USER",
        tenant=tenant,
    )
    mock = MockAIProvider(
        default=IntentResult(
            action_key="get_job_summary",
            confidence=0.95,
            extracted_payload={"job_no": "J-EX-001"},
            user_friendly_summary="",
            clarification_question=None,
            raw_response="{}",
        )
    )
    conv = ChatbotConversation.objects.create(tenant=tenant, user=user, title="perm test")
    engine = AgentEngine(user, tenant, provider=mock)
    result = engine.process_message(conv, "show me job J-EX-001")

    assert result["state"] == MessageState.PERMISSION_DENIED
