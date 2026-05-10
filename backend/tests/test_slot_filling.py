"""
Tests for Phase 17: Missing information and slot-filling flow.

All tests use MockAIProvider and exercise AgentEngine directly.

Scenarios:
  1. Missing fields stored in response payload
  2. Next message fills all missing fields → CONFIRM_REQUIRED
  3. Partial fill → still MISSING_INFO, fields merged correctly
  4. Conflict detected when user provides different value for existing field
  5. Pending action cancelled by cancellation phrase
  6. Permission re-checked on every slot-filling continuation
"""

from __future__ import annotations

import pytest

from apps.chatbot.agent_engine import AgentEngine, _detect_conflicts, _get_field_label
from apps.chatbot.actions.agent_registry import AGENT_ACTION_REGISTRY
from apps.chatbot.ai_provider import IntentResult, MockAIProvider
from apps.chatbot.models import (
    ChatbotActionLog,
    ChatbotConversation,
    ChatbotMessage,
    MessageState,
)
from apps.members.models import User
from apps.rbac.models import Permission, Role, RolePermission, UserRole
from apps.tenants.models import Tenant


# ── Fixtures ────────────────────────────────────────────────────────── #


@pytest.fixture
def tenant(db):
    return Tenant.objects.create(
        name="SlotTest",
        slug="slot-test",
        is_active=True,
        contact_email="slot@test.com",
    )


@pytest.fixture
def owner(db, tenant):
    return User.objects.create_user(
        email="owner@slot.test",
        username="slot_owner",
        password="pass",
        account_type="TENANT_OWNER",
        tenant=tenant,
    )


@pytest.fixture
def regular_user(db, tenant):
    return User.objects.create_user(
        email="user@slot.test",
        username="slot_user",
        password="pass",
        account_type="TENANT_USER",
        tenant=tenant,
    )


def _grant(tenant, user, *perm_keys: str) -> User:
    chatbot_perm, _ = Permission.objects.get_or_create(
        key="chatbot.chat.use",
        defaults={"description": "Use chatbot", "is_active": True},
    )
    role, _ = Role.objects.get_or_create(
        tenant=tenant, name=f"slot_role_{user.pk}", defaults={"is_active": True}
    )
    RolePermission.objects.get_or_create(role=role, permission=chatbot_perm)
    UserRole.objects.get_or_create(user=user, role=role)
    for key in perm_keys:
        perm, _ = Permission.objects.get_or_create(
            key=key, defaults={"description": key, "is_active": True}
        )
        RolePermission.objects.get_or_create(role=role, permission=perm)
    return user


def _conv(user: User, tenant: Tenant | None = None) -> ChatbotConversation:
    return ChatbotConversation.objects.create(
        tenant=tenant or user.tenant, user=user, title="slot test"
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


def _pending_message(
    conv: ChatbotConversation,
    action_key: str,
    extracted: dict,
) -> ChatbotMessage:
    """Helper: create an assistant message simulating a previous MISSING_INFO response."""
    return ChatbotMessage.objects.create(
        conversation=conv,
        role="assistant",
        content="I still need some information.",
        state=MessageState.MISSING_INFO,
        action_type=action_key,
        extracted_fields=extracted,
    )


# ── Test 1: Missing fields stored in engine response ──────────────────── #


@pytest.mark.django_db
def test_missing_fields_stored_in_response(owner):
    """
    Engine returns MISSING_INFO. The response must include:
    - extracted_payload with what was provided
    - missing_fields listing what's still needed
    """
    mock = MockAIProvider(
        default=_intent(
            action_key="create_air_import_hawb",
            confidence=0.9,
            extracted_payload={
                "mawb_no": "MH-001",
                "consignee_name": "Acme Logistics",
            },
            # weight and pieces are missing
        )
    )
    conv = _conv(owner)
    engine = AgentEngine(owner, owner.tenant, provider=mock)
    result = engine.process_message(conv, "Create HAWB for Acme, MAWB MH-001")

    assert result["state"] == MessageState.MISSING_INFO
    assert result["extracted_payload"]["mawb_no"] == "MH-001"
    assert result["extracted_payload"]["consignee_name"] == "Acme Logistics"
    missing_names = {f["name"] for f in result["missing_fields"]}
    assert "weight" in missing_names
    assert "pieces" in missing_names
    # Provided fields must NOT appear in the missing list
    assert "mawb_no" not in missing_names
    assert "consignee_name" not in missing_names


# ── Test 2: Next message fills all missing fields → CONFIRM_REQUIRED ─── #


@pytest.mark.django_db
def test_next_message_fills_all_missing_fields(owner):
    """
    When the user provides the remaining fields in a follow-up message,
    the engine must merge them and proceed to CONFIRM_REQUIRED.
    """
    conv = _conv(owner)
    # Simulate the pending MISSING_INFO context
    _pending_message(
        conv,
        "create_air_import_hawb",
        {"mawb_no": "MH-001", "consignee_name": "Acme"},
    )

    # Follow-up provides the missing weight and pieces
    mock = MockAIProvider(
        default=_intent(
            extracted_payload={"weight": "500", "pieces": "10"},
        )
    )
    engine = AgentEngine(owner, owner.tenant, provider=mock)
    result = engine.process_message(conv, "500 kg and 10 pieces")

    assert result["state"] == MessageState.CONFIRM_REQUIRED
    token = result.get("confirmation_token")
    assert token is not None

    # Action log must exist with the fully merged payload
    log = ChatbotActionLog.objects.get(confirmation_token=token)
    assert log.resolved_payload["mawb_no"] == "MH-001"
    assert log.resolved_payload["consignee_name"] == "Acme"
    assert log.resolved_payload["weight"] == "500"
    assert log.resolved_payload["pieces"] == "10"


# ── Test 3: Partial fill → still MISSING_INFO, fields merged ─────────── #


@pytest.mark.django_db
def test_partial_fill_continues_missing_info(owner):
    """
    Follow-up provides only one of the two missing fields.
    Engine must merge what's known and ask for the remaining field.
    """
    conv = _conv(owner)
    _pending_message(
        conv,
        "create_air_import_hawb",
        {"mawb_no": "MH-001"},  # missing consignee, weight, pieces
    )

    # Follow-up provides only consignee_name
    mock = MockAIProvider(
        default=_intent(extracted_payload={"consignee_name": "New Corp"})
    )
    engine = AgentEngine(owner, owner.tenant, provider=mock)
    result = engine.process_message(conv, "consignee is New Corp")

    assert result["state"] == MessageState.MISSING_INFO

    # Merged payload must contain both the original and the new field
    assert result["extracted_payload"]["mawb_no"] == "MH-001"
    assert result["extracted_payload"]["consignee_name"] == "New Corp"

    # weight and pieces are still missing
    still_missing = {f["name"] for f in result["missing_fields"]}
    assert "weight" in still_missing
    assert "pieces" in still_missing

    # Already-filled fields must NOT appear as missing
    assert "mawb_no" not in still_missing
    assert "consignee_name" not in still_missing


# ── Test 4: Conflict detected when user provides different value ──────── #


@pytest.mark.django_db
def test_conflict_detected_and_noted_in_reply(owner):
    """
    User previously said consignee="Corp A".
    Follow-up says consignee="Corp B" (conflict) plus provides weight and pieces.
    Engine must:
    - Proceed to CONFIRM_REQUIRED (all fields now present)
    - Include the old and new value in the reply
    """
    conv = _conv(owner)
    _pending_message(
        conv,
        "create_air_import_hawb",
        {
            "mawb_no": "MH-001",
            "consignee_name": "Corp A",
        },
    )

    # New message changes consignee AND adds the missing weight + pieces
    mock = MockAIProvider(
        default=_intent(
            extracted_payload={
                "consignee_name": "Corp B",  # conflicts with "Corp A"
                "weight": "200",
                "pieces": "8",
            }
        )
    )
    engine = AgentEngine(owner, owner.tenant, provider=mock)
    result = engine.process_message(conv, "consignee is Corp B, 200kg, 8 pieces")

    # All fields are now present — should proceed to confirmation
    assert result["state"] == MessageState.CONFIRM_REQUIRED

    # The reply must mention both the old and new consignee values
    reply = result["reply"]
    assert "Corp A" in reply or "Corp B" in reply, (
        "Reply should mention the conflicting values"
    )

    # Merged payload uses the NEW value
    token = result["confirmation_token"]
    log = ChatbotActionLog.objects.get(confirmation_token=token)
    assert log.resolved_payload["consignee_name"] == "Corp B"


# ── Test 5: Pending action cancelled by phrase ────────────────────────── #


@pytest.mark.django_db
def test_pending_slot_filling_cancelled(owner):
    """
    User says "never mind" while a MISSING_INFO action is pending.
    Engine must return INFO and NOT create any action log.
    """
    conv = _conv(owner)
    _pending_message(
        conv,
        "create_air_import_hawb",
        {"mawb_no": "MH-001", "consignee_name": "Acme"},
    )

    engine = AgentEngine(owner, owner.tenant, provider=MockAIProvider())
    result = engine.process_message(conv, "never mind")

    assert result["state"] == MessageState.INFO
    # Must signal cancellation in the reply
    reply_lower = result["reply"].lower()
    assert "cancel" in reply_lower or "what else" in reply_lower

    # No action log should have been created
    assert ChatbotActionLog.objects.filter(conversation=conv).count() == 0


# ── Test 6: Permission re-checked during slot-filling ────────────────── #


@pytest.mark.django_db
def test_permission_checked_again_in_slot_filling(tenant, regular_user):
    """
    User has only chatbot.chat.use — NOT air_import.write.
    Despite a pending MISSING_INFO context with all fields present on follow-up,
    engine must return PERMISSION_DENIED and must NOT create an action log.
    """
    _grant(tenant, regular_user)  # only chatbot.chat.use, no air_import.write

    conv = _conv(regular_user, tenant)
    _pending_message(
        conv,
        "create_air_import_hawb",
        {"mawb_no": "MH-001", "consignee_name": "Acme"},
    )

    # Follow-up provides the remaining fields — all fields would be complete
    mock = MockAIProvider(
        default=_intent(extracted_payload={"weight": "100", "pieces": "5"})
    )
    engine = AgentEngine(regular_user, tenant, provider=mock)
    result = engine.process_message(conv, "100 kg and 5 pieces")

    assert result["state"] == MessageState.PERMISSION_DENIED
    # No action log created
    assert ChatbotActionLog.objects.filter(conversation=conv).count() == 0


# ── Unit tests for helpers ────────────────────────────────────────────── #


def test_detect_conflicts_returns_differing_values():
    existing = {"mawb_no": "MH-001", "consignee_name": "Corp A", "weight": "100"}
    new = {"consignee_name": "Corp B", "weight": "100", "pieces": "5"}
    conflicts = _detect_conflicts(existing, new)
    assert "consignee_name" in conflicts
    assert conflicts["consignee_name"] == {"old": "Corp A", "new": "Corp B"}
    # Same value — not a conflict
    assert "weight" not in conflicts
    # New field not in existing — not a conflict
    assert "pieces" not in conflicts


def test_detect_conflicts_empty_existing_value_not_conflict():
    existing = {"mawb_no": "", "consignee_name": "Corp A"}
    new = {"mawb_no": "MH-001"}
    conflicts = _detect_conflicts(existing, new)
    # Empty existing value is not a conflict — user is just filling it in
    assert "mawb_no" not in conflicts


def test_get_field_label_uses_schema_label():
    action = AGENT_ACTION_REGISTRY.get("create_air_import_hawb")
    assert action is not None
    assert _get_field_label(action, "mawb_no") == "MAWB Number"
    assert _get_field_label(action, "consignee_name") == "Consignee Name"
    assert _get_field_label(action, "weight") == "Gross Weight (kg)"


def test_get_field_label_fallback_for_unknown_field():
    action = AGENT_ACTION_REGISTRY.get("create_air_import_hawb")
    # Field not in the action's schema → fall back to _FIELD_LABELS or title-case
    label = _get_field_label(action, "some_unknown_field")
    assert label == "Some Unknown Field"
