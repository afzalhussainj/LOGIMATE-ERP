"""
Tests for Phase 18: Confirmation and approval workflow.

All tests use MockAIProvider and exercise AgentEngine directly or via the REST
endpoint.  No real AI API key is required.

Scenarios:
  1. Sensitive action is PENDING (not executed) immediately after CONFIRM_REQUIRED
  2. execute_confirmed is idempotent — double call returns "already_executing"
  3. Rejected action is CANCELLED and cannot be executed
  4. Vague response ("ok") to a HIGH-risk action returns "unclear"
  5. Approved action creates a TenantAuditLog entry
  6. Failed execution stores error_message and sets status=FAILED
"""

from __future__ import annotations

from unittest.mock import patch

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.chatbot.actions.definitions import RiskLevel
from apps.chatbot.agent_engine import AgentEngine, _parse_confirmation_response
from apps.chatbot.ai_provider import IntentResult, MockAIProvider
from apps.chatbot.models import (
    ActionLogStatus,
    ChatbotActionLog,
    ChatbotConversation,
    ChatbotMessage,
    MessageState,
)
from apps.members.models import User
from apps.rbac.models import Permission, Role, RolePermission, UserRole
from apps.tenants.models import Tenant

CONFIRM_URL = "/api/v1/agent/actions/{pk}/confirm/"


# ── Fixtures ────────────────────────────────────────────────────────── #


@pytest.fixture
def tenant(db):
    return Tenant.objects.create(
        name="ConfirmTest",
        slug="confirm-test",
        is_active=True,
        contact_email="confirm@test.com",
    )


@pytest.fixture
def owner(db, tenant):
    return User.objects.create_user(
        email="owner@confirm.test",
        username="confirm_owner",
        password="pass",
        account_type="TENANT_OWNER",
        tenant=tenant,
    )


@pytest.fixture
def authed_owner(owner):
    client = APIClient()
    client.force_authenticate(user=owner)
    return client


# ── Helpers ───────────────────────────────────────────────────────────── #


def _conv(user: User, tenant: Tenant | None = None) -> ChatbotConversation:
    return ChatbotConversation.objects.create(
        tenant=tenant or user.tenant, user=user, title="confirm test"
    )


def _intent(**kwargs) -> IntentResult:
    defaults = dict(
        action_key=None,
        confidence=0.9,
        extracted_payload={},
        user_friendly_summary="",
        clarification_question=None,
        raw_response="{}",
    )
    defaults.update(kwargs)
    return IntentResult(**defaults)


def _pending_confirm_message(
    conv: ChatbotConversation,
    action_key: str,
    payload: dict,
    module: str = "air_import",
    entity_type: str = "AirImportHAWB",
) -> tuple[ChatbotMessage, ChatbotActionLog]:
    """
    Simulate a prior CONFIRM_REQUIRED assistant message with its PENDING action log.
    The view normally links these; we replicate that here for direct engine tests.
    """
    log = ChatbotActionLog.objects.create(
        tenant=conv.tenant,
        user=conv.user,
        conversation=conv,
        action_type=action_key,
        module=module,
        entity_type=entity_type,
        original_request="test pending",
        resolved_payload=payload,
        status=ActionLogStatus.PENDING,
    )
    msg = ChatbotMessage.objects.create(
        conversation=conv,
        role="assistant",
        content="Please confirm.",
        state=MessageState.CONFIRM_REQUIRED,
        action_type=action_key,
    )
    # Mirror what AgentChatView does: link log → message
    ChatbotActionLog.objects.filter(id=log.id).update(message=msg)
    log.refresh_from_db()
    return msg, log


_HAWB_PAYLOAD = {
    "mawb_no": "MH-001",
    "consignee_name": "Acme Logistics",
    "weight": "500",
    "pieces": "10",
}


# ── Test 1: Action is PENDING before confirmation ─────────────────────── #


@pytest.mark.django_db
def test_sensitive_action_pending_before_confirmation(owner):
    """
    After the engine returns CONFIRM_REQUIRED the action log must be PENDING
    (not EXECUTED, not CONFIRMED).  No execution should have taken place.
    """
    mock = MockAIProvider(
        default=_intent(
            action_key="create_air_import_hawb",
            confidence=0.97,
            extracted_payload=_HAWB_PAYLOAD,
        )
    )
    conv = _conv(owner)
    engine = AgentEngine(owner, owner.tenant, provider=mock)
    result = engine.process_message(conv, "create hawb for acme")

    assert result["state"] == MessageState.CONFIRM_REQUIRED
    token = result["confirmation_token"]
    assert token is not None

    log = ChatbotActionLog.objects.get(confirmation_token=token)
    assert log.status == ActionLogStatus.PENDING
    assert log.executed_at is None
    assert log.execution_result is None

    # Rich confirmation message must mention the action name and user email
    reply = result["reply"]
    assert "Create Air Import HAWB" in reply
    assert owner.email in reply


# ── Test 2: execute_confirmed is idempotent ───────────────────────────── #


@pytest.mark.django_db
def test_execute_confirmed_idempotent(owner):
    """
    Calling execute_confirmed a second time (after the log is already
    EXECUTING/EXECUTED) must return "already_executing" without double-writing.
    """
    conv = _conv(owner)
    log = ChatbotActionLog.objects.create(
        tenant=owner.tenant,
        user=owner,
        conversation=conv,
        action_type="create_air_import_hawb",
        module="air_import",
        entity_type="AirImportHAWB",
        original_request="test idempotency",
        resolved_payload=_HAWB_PAYLOAD,
        status=ActionLogStatus.CONFIRMED,
    )

    engine = AgentEngine(owner, owner.tenant, provider=MockAIProvider())

    result1 = engine.execute_confirmed(log)
    assert result1["status"] == "executed"

    # Second call: log is now EXECUTED (not CONFIRMED) → filter returns 0 rows
    result2 = engine.execute_confirmed(log)
    assert result2["status"] == "already_executing"


# ── Test 3: Rejected action is CANCELLED ─────────────────────────────── #


@pytest.mark.django_db
def test_rejected_action_is_cancelled_and_not_executed(owner):
    """
    Replying "no" to a CONFIRM_REQUIRED action cancels it.
    A subsequent execute_confirmed call must also be a no-op.
    """
    conv = _conv(owner)
    _, log = _pending_confirm_message(conv, "create_air_import_hawb", _HAWB_PAYLOAD)

    engine = AgentEngine(owner, owner.tenant, provider=MockAIProvider())
    result = engine.process_message(conv, "no thanks")

    assert result["state"] == MessageState.INFO

    log.refresh_from_db()
    assert log.status == ActionLogStatus.CANCELLED

    # Trying to execute a CANCELLED log is a no-op (filter on CONFIRMED finds nothing)
    exec_result = engine.execute_confirmed(log)
    assert exec_result["status"] == "already_executing"


# ── Test 4: Vague response to HIGH-risk action returns "unclear" ──────── #


def test_high_risk_vague_confirmation_parsed_as_unclear():
    """
    "ok" or "sure" alone for HIGH-risk must return "unclear".
    "yes" for HIGH-risk must return "confirmed".
    "no" for HIGH-risk must return "rejected".
    For MEDIUM-risk, "ok" is fine → "confirmed".
    """
    assert _parse_confirmation_response("ok", RiskLevel.HIGH) == "unclear"
    assert _parse_confirmation_response("sure", RiskLevel.HIGH) == "unclear"
    assert _parse_confirmation_response("yeah", RiskLevel.HIGH) == "unclear"
    assert _parse_confirmation_response("yes", RiskLevel.HIGH) == "confirmed"
    assert _parse_confirmation_response("confirm", RiskLevel.HIGH) == "confirmed"
    assert _parse_confirmation_response("no", RiskLevel.HIGH) == "rejected"
    assert _parse_confirmation_response("cancel", RiskLevel.HIGH) == "rejected"

    # CRITICAL obeys the same strict rule
    assert _parse_confirmation_response("ok", RiskLevel.CRITICAL) == "unclear"
    assert _parse_confirmation_response("confirm", RiskLevel.CRITICAL) == "confirmed"

    # MEDIUM: vague phrases are accepted
    assert _parse_confirmation_response("ok", RiskLevel.MEDIUM) == "confirmed"
    assert _parse_confirmation_response("sure", RiskLevel.MEDIUM) == "confirmed"


# ── Test 5: Approved action creates a TenantAuditLog entry ───────────── #


@pytest.mark.django_db
def test_approved_action_creates_tenant_audit_log(owner):
    """
    After execute_confirmed succeeds, TenantAuditLog must have one entry
    for the correct tenant, module, and entity_type.
    """
    from apps.reporting.models import TenantAuditLog

    conv = _conv(owner)
    log = ChatbotActionLog.objects.create(
        tenant=owner.tenant,
        user=owner,
        conversation=conv,
        action_type="create_air_import_hawb",
        module="air_import",
        entity_type="AirImportHAWB",
        original_request="test audit",
        resolved_payload=_HAWB_PAYLOAD,
        status=ActionLogStatus.CONFIRMED,
        approved_by=owner,
        approved_at=timezone.now(),
    )

    engine = AgentEngine(owner, owner.tenant, provider=MockAIProvider())
    result = engine.execute_confirmed(log)

    assert result["status"] == "executed"
    assert TenantAuditLog.objects.filter(
        tenant=owner.tenant,
        module="air_import",
        entity_type="AirImportHAWB",
    ).exists()


# ── Test 6: Failed execution stores error_message ────────────────────── #


@pytest.mark.django_db
def test_failed_execution_stores_error_message(owner):
    """
    When _dispatch_execution raises, the action log must transition to
    FAILED and the error_message field must contain the exception text.
    """
    conv = _conv(owner)
    log = ChatbotActionLog.objects.create(
        tenant=owner.tenant,
        user=owner,
        conversation=conv,
        action_type="create_air_import_hawb",
        module="air_import",
        entity_type="AirImportHAWB",
        original_request="test failure",
        resolved_payload=_HAWB_PAYLOAD,
        status=ActionLogStatus.CONFIRMED,
    )

    engine = AgentEngine(owner, owner.tenant, provider=MockAIProvider())

    with patch.object(
        engine, "_dispatch_execution",
        side_effect=ValueError("DB constraint violated")
    ):
        result = engine.execute_confirmed(log)

    assert result["status"] == "failed"
    assert "DB constraint violated" in result["error"]

    log.refresh_from_db()
    assert log.status == ActionLogStatus.FAILED
    assert "DB constraint violated" in log.error_message
