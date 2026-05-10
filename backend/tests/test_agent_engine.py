"""
Tests for Phase 16: AgentEngine and AI provider adapter.

All tests use MockAIProvider — no real AI API key is needed.
The engine is exercised both directly and through the HTTP endpoint.

Scenarios:
  1. Intent extracted → sensitive action → CONFIRM_REQUIRED
  2. Low confidence → INFO with clarification question
  3. Unknown action_key from AI → rejected → INFO
  4. Missing required fields → MISSING_INFO
  5. Permission denied before execution → PERMISSION_DENIED
  6. Read-only action executes without confirmation → COMPLETED
  7. Sensitive action creates ChatbotActionLog in DB → CONFIRM_REQUIRED
"""

from __future__ import annotations

import uuid
from unittest.mock import patch

import pytest
from rest_framework.test import APIClient

from apps.chatbot.agent_engine import AgentEngine
from apps.chatbot.ai_provider import IntentResult, MockAIProvider
from apps.chatbot.models import (
    ActionLogStatus,
    ChatbotActionLog,
    ChatbotConversation,
    MessageState,
)
from apps.members.models import User
from apps.rbac.models import Permission, Role, RolePermission, UserRole
from apps.tenants.models import Tenant

CHAT_URL = "/api/v1/agent/chat/"


# ── Fixtures ────────────────────────────────────────────────────────── #


@pytest.fixture
def tenant(db):
    return Tenant.objects.create(
        name="EngineTest",
        slug="engine-test",
        is_active=True,
        contact_email="engine@test.com",
    )


@pytest.fixture
def owner(db, tenant):
    return User.objects.create_user(
        email="owner@engine.test",
        username="eng_owner",
        password="pass",
        account_type="TENANT_OWNER",
        tenant=tenant,
    )


@pytest.fixture
def regular_user(db, tenant):
    return User.objects.create_user(
        email="user@engine.test",
        username="eng_user",
        password="pass",
        account_type="TENANT_USER",
        tenant=tenant,
    )


@pytest.fixture
def authed_owner(owner):
    client = APIClient()
    client.force_authenticate(user=owner)
    return client


def _grant(tenant, user, *perm_keys: str) -> User:
    chatbot_perm, _ = Permission.objects.get_or_create(
        key="chatbot.chat.use",
        defaults={"description": "Use chatbot", "is_active": True},
    )
    role, _ = Role.objects.get_or_create(
        tenant=tenant, name=f"eng_role_{user.pk}", defaults={"is_active": True}
    )
    RolePermission.objects.get_or_create(role=role, permission=chatbot_perm)
    UserRole.objects.get_or_create(user=user, role=role)
    for key in perm_keys:
        perm, _ = Permission.objects.get_or_create(
            key=key, defaults={"description": key, "is_active": True}
        )
        RolePermission.objects.get_or_create(role=role, permission=perm)
    return user


# ── Helpers ───────────────────────────────────────────────────────────── #


def _intent(**kwargs) -> IntentResult:
    defaults = dict(
        action_key=None,
        confidence=0.9,
        extracted_payload={},
        user_friendly_summary="Ready to proceed.",
        clarification_question=None,
        raw_response="{}",
    )
    defaults.update(kwargs)
    return IntentResult(**defaults)


def _conv(user) -> ChatbotConversation:
    return ChatbotConversation.objects.create(
        tenant=user.tenant, user=user, title="test"
    )


# ── Test 1: Intent extracted, sensitive action → CONFIRM_REQUIRED ─────── #


@pytest.mark.django_db
def test_extracts_action_routes_to_confirmation(authed_owner):
    """
    POST /api/v1/agent/chat/ with mocked engine process_message returning
    CONFIRM_REQUIRED should surface confirmation_token in the response.
    """
    fake_token = str(uuid.uuid4())
    with patch("apps.chatbot.views_agent.AgentEngine") as MockEngineClass:
        instance = MockEngineClass.return_value
        instance.process_message.return_value = {
            "state": MessageState.CONFIRM_REQUIRED,
            "reply": "Create HAWB under MH-001 for Test Corp.\n\nPlease confirm.",
            "action_key": "create_air_import_hawb",
            "confirmation_token": fake_token,
            "confirmation_summary": "Create HAWB under MH-001 for Test Corp.",
        }
        resp = authed_owner.post(
            CHAT_URL, {"message": "create hawb for test corp"}, format="json"
        )

    assert resp.status_code == 200
    assert resp.data["state"] == MessageState.CONFIRM_REQUIRED
    assert resp.data["confirmation_token"] == fake_token


# ── Test 2: Low confidence → INFO with clarification ─────────────────── #


@pytest.mark.django_db
def test_low_confidence_returns_clarification(owner):
    """
    MockAIProvider returns confidence=0.3 (below threshold).
    Engine must return INFO with the clarification question.
    """
    mock = MockAIProvider(
        default=_intent(
            action_key="create_air_import_hawb",
            confidence=0.3,
            clarification_question="Did you mean to create a new HAWB?",
        )
    )
    conv = _conv(owner)
    engine = AgentEngine(owner, owner.tenant, provider=mock)
    result = engine.process_message(conv, "do something vague")

    assert result["state"] == MessageState.INFO
    assert "Did you mean to create a new HAWB?" in result["reply"]


# ── Test 3: Unknown action_key is rejected ────────────────────────────── #


@pytest.mark.django_db
def test_unknown_action_key_rejected(owner):
    """
    AI returns an action_key not in AGENT_ACTION_REGISTRY.
    Engine must reject it and return INFO without creating an action log.
    """
    mock = MockAIProvider(
        default=_intent(
            action_key="teleport_shipment",  # not a real action
            confidence=0.99,
            user_friendly_summary="Teleporting shipment…",
        )
    )
    conv = _conv(owner)
    engine = AgentEngine(owner, owner.tenant, provider=mock)
    result = engine.process_message(conv, "teleport my shipment")

    assert result["state"] == MessageState.INFO
    assert result.get("confirmation_token") is None
    assert ChatbotActionLog.objects.filter(conversation=conv).count() == 0


# ── Test 4: Missing required fields → MISSING_INFO ───────────────────── #


@pytest.mark.django_db
def test_missing_fields_returns_missing_info_state(owner):
    """
    AI extracts create_air_import_hawb but only supplies mawb_no.
    Engine must return MISSING_INFO listing the remaining required fields.
    """
    mock = MockAIProvider(
        default=_intent(
            action_key="create_air_import_hawb",
            confidence=0.9,
            extracted_payload={"mawb_no": "MH-2024-001"},  # missing 3 required fields
            user_friendly_summary="Creating HAWB…",
        )
    )
    conv = _conv(owner)
    engine = AgentEngine(owner, owner.tenant, provider=mock)
    result = engine.process_message(conv, "create hawb MH-2024-001")

    assert result["state"] == MessageState.MISSING_INFO
    missing_names = {f["name"] for f in result["missing_fields"]}
    assert "consignee_name" in missing_names
    assert "weight" in missing_names
    assert "pieces" in missing_names
    # mawb_no was provided — must not appear in missing
    assert "mawb_no" not in missing_names


# ── Test 5: Permission denied before execution ────────────────────────── #


@pytest.mark.django_db
def test_permission_denied_before_execution(tenant, regular_user):
    """
    User has chatbot.chat.use but NOT air_import.write.
    Engine must return PERMISSION_DENIED without creating any action log.
    """
    _grant(tenant, regular_user)  # only chatbot.chat.use

    mock = MockAIProvider(
        default=_intent(
            action_key="create_air_import_hawb",
            confidence=0.95,
            extracted_payload={
                "mawb_no": "MH-2024-001",
                "consignee_name": "Acme",
                "weight": "100",
                "pieces": "5",
            },
        )
    )
    conv = _conv(regular_user)
    engine = AgentEngine(regular_user, tenant, provider=mock)
    result = engine.process_message(conv, "create hawb")

    assert result["state"] == MessageState.PERMISSION_DENIED
    assert ChatbotActionLog.objects.filter(conversation=conv).count() == 0


# ── Test 6: Read-only action executes without confirmation ────────────── #


@pytest.mark.django_db
def test_read_only_action_executes_without_confirmation(owner):
    """
    AI extracts get_job_profitability (READ_ONLY, no confirmation).
    Engine must return COMPLETED with no confirmation_token.
    """
    mock = MockAIProvider(
        default=_intent(
            action_key="get_job_profitability",
            confidence=0.92,
            extracted_payload={"job_no": "J-2024-001"},
            user_friendly_summary="Fetching profitability for J-2024-001.",
        )
    )
    conv = _conv(owner)

    with patch(
        "apps.chatbot.actions.queries.GetJobProfitabilityHandler.execute",
        return_value={
            "reply": "Job J-2024-001: Revenue $5,000 / Cost $3,000 / Margin 40%"
        },
    ):
        engine = AgentEngine(owner, owner.tenant, provider=mock)
        result = engine.process_message(conv, "show profit for J-2024-001")

    assert result["state"] == MessageState.COMPLETED
    assert result.get("confirmation_token") is None


# ── Test 7: Sensitive action creates ChatbotActionLog ─────────────────── #


@pytest.mark.django_db
def test_sensitive_action_creates_action_log_confirm_required(owner):
    """
    AI returns a fully-populated create_air_import_hawb intent.
    Engine must create a ChatbotActionLog (status=pending) and return CONFIRM_REQUIRED.
    """
    mock = MockAIProvider(
        default=_intent(
            action_key="create_air_import_hawb",
            confidence=0.97,
            extracted_payload={
                "mawb_no": "MH-2024-099",
                "consignee_name": "Global Freight Ltd",
                "weight": "1200",
                "pieces": "25",
            },
            user_friendly_summary="Create HAWB under MH-2024-099 for Global Freight Ltd.",
        )
    )
    conv = _conv(owner)
    engine = AgentEngine(owner, owner.tenant, provider=mock)
    result = engine.process_message(
        conv, "create hawb MH-2024-099 global freight 1200kg 25pcs"
    )

    assert result["state"] == MessageState.CONFIRM_REQUIRED
    token = result.get("confirmation_token")
    assert token is not None

    log = ChatbotActionLog.objects.get(confirmation_token=token)
    assert log.status == ActionLogStatus.PENDING
    assert log.action_type == "create_air_import_hawb"
    assert log.tenant_id == owner.tenant_id
    assert log.user_id == owner.id
    assert log.resolved_payload["mawb_no"] == "MH-2024-099"
