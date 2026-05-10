"""
Tests for the AI chatbot module.

Covers:
  - Permission checks (platform owner blocked, tenant owner allowed, tenant user requires perm)
  - Missing field detection
  - Confirmation flow (create → confirm → execute)
  - Confirmation cancellation
  - Read-only action execution
  - Audit log creation
  - Fallback when AI provider is unavailable
"""

from __future__ import annotations

import uuid
from unittest.mock import MagicMock, patch

import pytest
from rest_framework.test import APIClient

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


# ── Fixtures ────────────────────────────────────────────────────────── #


@pytest.fixture
def tenant(db):
    return Tenant.objects.create(
        name="ChatbotTest", slug="chatbot-test", is_active=True,
        contact_email="bot@test.com",
    )


@pytest.fixture
def owner(db, tenant):
    user = User.objects.create_user(
        email="owner@chatbot.test", username="bot_owner",
        password="pass", account_type="TENANT_OWNER", tenant=tenant,
    )
    return user


@pytest.fixture
def regular_user(db, tenant):
    return User.objects.create_user(
        email="user@chatbot.test", username="bot_user",
        password="pass", account_type="TENANT_USER", tenant=tenant,
    )


@pytest.fixture
def platform_owner(db):
    return User.objects.create_user(
        email="platform@chatbot.test", username="bot_platform",
        password="pass", account_type="PLATFORM_OWNER",
    )


@pytest.fixture
def chatbot_permission(db):
    perm, _ = Permission.objects.get_or_create(
        key="chatbot.chat.use",
        defaults={"description": "Use chatbot", "is_active": True},
    )
    return perm


@pytest.fixture
def user_with_chatbot_perm(db, tenant, regular_user, chatbot_permission):
    role, _ = Role.objects.get_or_create(
        tenant=tenant, name="ChatbotRole",
        defaults={"is_active": True},
    )
    RolePermission.objects.get_or_create(role=role, permission=chatbot_permission)
    UserRole.objects.get_or_create(user=regular_user, role=role)
    return regular_user


@pytest.fixture
def authed_owner(tenant, owner):
    client = APIClient()
    client.force_authenticate(user=owner)
    return client


@pytest.fixture
def authed_user_no_perm(tenant, regular_user):
    client = APIClient()
    client.force_authenticate(user=regular_user)
    return client


@pytest.fixture
def authed_user_with_perm(tenant, user_with_chatbot_perm):
    client = APIClient()
    client.force_authenticate(user=user_with_chatbot_perm)
    return client


@pytest.fixture
def authed_platform(tenant, platform_owner):
    client = APIClient()
    client.force_authenticate(user=platform_owner)
    return client


# ── Helpers ─────────────────────────────────────────────────────────── #

CHAT_URL = "/api/v1/tenant/chatbot/chat"
CONFIRM_URL = "/api/v1/tenant/chatbot/confirm"
CONVS_URL = "/api/v1/tenant/chatbot/conversations"


def _mock_intent(is_action=False, action_type=None, fields=None, reply="OK"):
    return {
        "is_action": is_action,
        "action_type": action_type,
        "extracted_fields": fields or {},
        "natural_reply": reply,
    }


# ── Permission tests ─────────────────────────────────────────────────── #


@pytest.mark.django_db
def test_platform_owner_blocked(authed_platform):
    resp = authed_platform.post(CHAT_URL, {"message": "hello"}, format="json")
    assert resp.status_code == 403


@pytest.mark.django_db
def test_tenant_user_without_perm_blocked(authed_user_no_perm):
    resp = authed_user_no_perm.post(CHAT_URL, {"message": "hello"}, format="json")
    assert resp.status_code == 403


@pytest.mark.django_db
def test_tenant_owner_allowed(authed_owner):
    with patch(
        "apps.chatbot.engine.get_ai_client",
        return_value=MagicMock(
            extract_intent=MagicMock(return_value=_mock_intent(reply="Hi!"))
        ),
    ):
        resp = authed_owner.post(CHAT_URL, {"message": "hello"}, format="json")
    assert resp.status_code == 200
    assert resp.data["state"] == MessageState.INFO


@pytest.mark.django_db
def test_tenant_user_with_perm_allowed(authed_user_with_perm):
    with patch(
        "apps.chatbot.engine.get_ai_client",
        return_value=MagicMock(
            extract_intent=MagicMock(return_value=_mock_intent(reply="Hi!"))
        ),
    ):
        resp = authed_user_with_perm.post(CHAT_URL, {"message": "hello"}, format="json")
    assert resp.status_code == 200


# ── Conversation management ──────────────────────────────────────────── #


@pytest.mark.django_db
def test_new_conversation_created_on_first_message(authed_owner):
    with patch(
        "apps.chatbot.engine.get_ai_client",
        return_value=MagicMock(
            extract_intent=MagicMock(return_value=_mock_intent(reply="Hello!"))
        ),
    ):
        resp = authed_owner.post(CHAT_URL, {"message": "Hi there"}, format="json")
    assert resp.status_code == 200
    assert "conversation_id" in resp.data
    conv_id = resp.data["conversation_id"]
    assert ChatbotConversation.objects.filter(id=conv_id).exists()


@pytest.mark.django_db
def test_existing_conversation_reused(authed_owner, owner, tenant):
    conv = ChatbotConversation.objects.create(
        tenant=tenant, user=owner, title="Existing"
    )
    with patch(
        "apps.chatbot.engine.get_ai_client",
        return_value=MagicMock(
            extract_intent=MagicMock(return_value=_mock_intent(reply="Yep"))
        ),
    ):
        resp = authed_owner.post(
            CHAT_URL,
            {"message": "follow up", "conversation_id": str(conv.id)},
            format="json",
        )
    assert resp.status_code == 200
    assert resp.data["conversation_id"] == str(conv.id)


@pytest.mark.django_db
def test_unknown_conversation_id_returns_404(authed_owner):
    resp = authed_owner.post(
        CHAT_URL,
        {"message": "test", "conversation_id": str(uuid.uuid4())},
        format="json",
    )
    assert resp.status_code == 404


# ── Action permission denied ─────────────────────────────────────────── #


@pytest.mark.django_db
def test_action_blocked_when_user_lacks_module_perm(authed_user_with_perm):
    intent = _mock_intent(
        is_action=True,
        action_type="create_air_import_hawb",
        reply="Creating HAWB",
    )
    with patch(
        "apps.chatbot.engine.get_ai_client",
        return_value=MagicMock(extract_intent=MagicMock(return_value=intent)),
    ):
        resp = authed_user_with_perm.post(
            CHAT_URL, {"message": "create hawb"}, format="json"
        )
    assert resp.status_code == 200
    assert resp.data["state"] == MessageState.PERMISSION_DENIED


# ── Missing fields ───────────────────────────────────────────────────── #


@pytest.mark.django_db
def test_missing_fields_returned_when_incomplete(authed_owner):
    intent = _mock_intent(
        is_action=True,
        action_type="create_air_import_hawb",
        fields={"mawb_no": "MH-001"},  # missing consignee, weight, pieces
        reply="Let me create the HAWB",
    )
    with patch(
        "apps.chatbot.engine.get_ai_client",
        return_value=MagicMock(extract_intent=MagicMock(return_value=intent)),
    ):
        resp = authed_owner.post(
            CHAT_URL, {"message": "create hawb MH-001"}, format="json"
        )
    assert resp.status_code == 200
    assert resp.data["state"] == MessageState.MISSING_INFO
    missing_names = [f["name"] for f in resp.data["missing_fields"]]
    assert "consignee_name" in missing_names
    assert "weight" in missing_names
    assert "pieces" in missing_names


# ── Confirmation flow ────────────────────────────────────────────────── #


@pytest.mark.django_db
def test_confirmation_required_for_sensitive_action(authed_owner, owner, tenant):
    intent = _mock_intent(
        is_action=True,
        action_type="create_air_import_hawb",
        fields={
            "mawb_no": "MH-TEST-001",
            "consignee_name": "Test Corp",
            "weight": "100",
            "pieces": "5",
        },
        reply="Creating HAWB",
    )

    from apps.air_import.models import AirImportMAWB
    from apps.foundation.models import Party

    # We stub resolve_fields to avoid real DB lookups
    with (
        patch(
            "apps.chatbot.engine.get_ai_client",
            return_value=MagicMock(extract_intent=MagicMock(return_value=intent)),
        ),
        patch(
            "apps.chatbot.actions.air_import.CreateAirImportHAWBHandler.resolve_fields",
            return_value={"mawb": 1, "_mawb_no": "MH-TEST-001", "consignee": 2,
                          "_consignee_name": "Test Corp", "weight": "100", "pieces": 5},
        ),
    ):
        resp = authed_owner.post(
            CHAT_URL,
            {"message": "create hawb MH-TEST-001 consignee Test Corp 100kg 5pcs"},
            format="json",
        )

    assert resp.status_code == 200
    assert resp.data["state"] == MessageState.CONFIRM_REQUIRED
    assert resp.data["confirmation_token"] is not None
    token = resp.data["confirmation_token"]
    assert ChatbotActionLog.objects.filter(
        confirmation_token=token, status=ActionLogStatus.PENDING
    ).exists()


@pytest.mark.django_db
def test_cancel_action_sets_cancelled_status(authed_owner, owner, tenant):
    conv = ChatbotConversation.objects.create(
        tenant=tenant, user=owner, title="Test"
    )
    action_log = ChatbotActionLog.objects.create(
        tenant=tenant,
        user=owner,
        conversation=conv,
        action_type="create_air_import_hawb",
        module="air_import",
        entity_type="AirImportHAWB",
        original_request="create hawb",
        resolved_payload={},
    )
    token = str(action_log.confirmation_token)

    resp = authed_owner.post(
        CONFIRM_URL,
        {"confirmation_token": token, "confirmed": False},
        format="json",
    )
    assert resp.status_code == 200
    assert resp.data["state"] == MessageState.INFO
    action_log.refresh_from_db()
    assert action_log.status == ActionLogStatus.CANCELLED


@pytest.mark.django_db
def test_confirm_executes_action_and_logs_audit(authed_owner, owner, tenant):
    from apps.reporting.models import TenantAuditLog

    conv = ChatbotConversation.objects.create(
        tenant=tenant, user=owner, title="Test"
    )
    action_log = ChatbotActionLog.objects.create(
        tenant=tenant,
        user=owner,
        conversation=conv,
        action_type="create_air_import_hawb",
        module="air_import",
        entity_type="AirImportHAWB",
        original_request="create hawb",
        resolved_payload={"mawb": 99, "_mawb_no": "MH-001", "consignee": 99,
                          "_consignee_name": "Acme", "weight": "100", "pieces": 5},
    )
    token = str(action_log.confirmation_token)

    fake_result = {"id": 42, "hawb_no": "HB-001", "job_no": "J-001"}
    with patch(
        "apps.chatbot.actions.air_import.CreateAirImportHAWBHandler.execute",
        return_value=fake_result,
    ):
        resp = authed_owner.post(
            CONFIRM_URL,
            {"confirmation_token": token, "confirmed": True},
            format="json",
        )

    assert resp.status_code == 200
    assert resp.data["state"] == MessageState.COMPLETED
    action_log.refresh_from_db()
    assert action_log.status == ActionLogStatus.EXECUTED
    assert action_log.entity_id == "42"

    audit = TenantAuditLog.objects.filter(module="chatbot").first()
    assert audit is not None
    assert audit.tenant_id == tenant.id
    assert audit.user_id == owner.id


@pytest.mark.django_db
def test_confirm_with_wrong_tenant_returns_404(authed_owner, owner, tenant, db):
    other_tenant = Tenant.objects.create(
        name="Other", slug="other-tenant", is_active=True,
        contact_email="other@other.com",
    )
    other_owner = User.objects.create_user(
        email="other@other.com", username="other_owner",
        password="pass", account_type="TENANT_OWNER", tenant=other_tenant,
    )
    conv = ChatbotConversation.objects.create(
        tenant=other_tenant, user=other_owner, title="Other"
    )
    action_log = ChatbotActionLog.objects.create(
        tenant=other_tenant,
        user=other_owner,
        conversation=conv,
        action_type="create_air_import_hawb",
        module="air_import",
        entity_type="AirImportHAWB",
        original_request="test",
        resolved_payload={},
    )
    resp = authed_owner.post(
        CONFIRM_URL,
        {"confirmation_token": str(action_log.confirmation_token), "confirmed": True},
        format="json",
    )
    assert resp.status_code == 404


# ── Read-only action ─────────────────────────────────────────────────── #


@pytest.mark.django_db
def test_read_action_executes_immediately_no_confirmation(authed_owner):
    intent = _mock_intent(
        is_action=True,
        action_type="list_jobs",
        reply="Listing jobs",
    )
    with (
        patch(
            "apps.chatbot.engine.get_ai_client",
            return_value=MagicMock(extract_intent=MagicMock(return_value=intent)),
        ),
        patch(
            "apps.chatbot.actions.queries.ListJobsHandler.execute",
            return_value={"reply": "No jobs found."},
        ),
    ):
        resp = authed_owner.post(
            CHAT_URL, {"message": "list jobs"}, format="json"
        )
    assert resp.status_code == 200
    assert resp.data["state"] == MessageState.COMPLETED
    assert resp.data["confirmation_token"] is None


# ── Conversation list ────────────────────────────────────────────────── #


@pytest.mark.django_db
def test_list_conversations(authed_owner, owner, tenant):
    ChatbotConversation.objects.create(tenant=tenant, user=owner, title="Conv A")
    ChatbotConversation.objects.create(tenant=tenant, user=owner, title="Conv B")
    resp = authed_owner.get(CONVS_URL)
    assert resp.status_code == 200
    assert resp.data["count"] == 2


@pytest.mark.django_db
def test_conversation_detail(authed_owner, owner, tenant):
    conv = ChatbotConversation.objects.create(tenant=tenant, user=owner, title="X")
    ChatbotMessage.objects.create(
        conversation=conv, role="user", content="hello", state="info"
    )
    resp = authed_owner.get(f"{CONVS_URL}/{conv.id}")
    assert resp.status_code == 200
    assert len(resp.data["messages"]) == 1


@pytest.mark.django_db
def test_delete_conversation(authed_owner, owner, tenant):
    conv = ChatbotConversation.objects.create(tenant=tenant, user=owner, title="X")
    resp = authed_owner.delete(f"{CONVS_URL}/{conv.id}")
    assert resp.status_code == 204
    assert not ChatbotConversation.objects.filter(id=conv.id).exists()


# ── Fallback client ──────────────────────────────────────────────────── #


@pytest.mark.django_db
def test_fallback_client_returns_info_when_no_match(authed_owner):
    """Without AI_API_KEY set the FallbackClient is used; unknown intent → info."""
    with patch.dict("os.environ", {"AI_API_KEY": ""}):
        resp = authed_owner.post(
            CHAT_URL, {"message": "what is the weather today?"}, format="json"
        )
    assert resp.status_code == 200
    assert resp.data["state"] == MessageState.INFO


# ── Phase 14 enhancements ────────────────────────────────────────────── #


@pytest.mark.django_db
def test_conversation_default_status_is_active(authed_owner, owner, tenant):
    """New conversations must start with status=active."""
    with patch(
        "apps.chatbot.engine.get_ai_client",
        return_value=MagicMock(
            extract_intent=MagicMock(return_value=_mock_intent(reply="Hi!"))
        ),
    ):
        resp = authed_owner.post(CHAT_URL, {"message": "hello"}, format="json")
    assert resp.status_code == 200
    conv = ChatbotConversation.objects.get(id=resp.data["conversation_id"])
    assert conv.status == "active"


@pytest.mark.django_db
def test_conversation_status_field_can_be_archived(db, owner, tenant):
    """status field persists changes to archived."""
    conv = ChatbotConversation.objects.create(
        tenant=tenant, user=owner, title="Archive me"
    )
    assert conv.status == "active"
    conv.status = "archived"
    conv.save(update_fields=["status"])
    conv.refresh_from_db()
    assert conv.status == "archived"


@pytest.mark.django_db
def test_message_metadata_field_is_stored(db, owner, tenant):
    """metadata JSONField on ChatbotMessage persists arbitrary dicts."""
    conv = ChatbotConversation.objects.create(
        tenant=tenant, user=owner, title="Meta test"
    )
    meta = {"intent_confidence": 0.97, "model": "claude-haiku-4-5"}
    msg = ChatbotMessage.objects.create(
        conversation=conv,
        role="assistant",
        content="Here is your info.",
        state="info",
        metadata=meta,
    )
    msg.refresh_from_db()
    assert msg.metadata == meta


@pytest.mark.django_db
def test_action_log_result_summary_populated_on_success(authed_owner, owner, tenant):
    """result_summary is written to the action log after successful execution."""
    conv = ChatbotConversation.objects.create(
        tenant=tenant, user=owner, title="Summary test"
    )
    action_log = ChatbotActionLog.objects.create(
        tenant=tenant,
        user=owner,
        conversation=conv,
        action_type="create_air_import_hawb",
        module="air_import",
        entity_type="AirImportHAWB",
        original_request="create hawb",
        resolved_payload={"mawb": 99, "_mawb_no": "MH-S01", "consignee": 99,
                          "_consignee_name": "SummaryCo", "weight": "50", "pieces": 2},
    )
    fake_result = {"id": 77, "hawb_no": "HB-S01", "job_no": "J-S01"}
    with patch(
        "apps.chatbot.actions.air_import.CreateAirImportHAWBHandler.execute",
        return_value=fake_result,
    ):
        authed_owner.post(
            CONFIRM_URL,
            {"confirmation_token": str(action_log.confirmation_token), "confirmed": True},
            format="json",
        )
    action_log.refresh_from_db()
    assert action_log.status == ActionLogStatus.EXECUTED
    assert action_log.result_summary != ""


@pytest.mark.django_db
def test_action_log_error_message_populated_on_failure(authed_owner, owner, tenant):
    """error_message is written to the action log when execution raises."""
    conv = ChatbotConversation.objects.create(
        tenant=tenant, user=owner, title="Error test"
    )
    action_log = ChatbotActionLog.objects.create(
        tenant=tenant,
        user=owner,
        conversation=conv,
        action_type="create_air_import_hawb",
        module="air_import",
        entity_type="AirImportHAWB",
        original_request="create hawb",
        resolved_payload={"mawb": 99, "_mawb_no": "MH-E01", "consignee": 99,
                          "_consignee_name": "ErrorCo", "weight": "50", "pieces": 2},
    )
    with patch(
        "apps.chatbot.actions.air_import.CreateAirImportHAWBHandler.execute",
        side_effect=ValueError("MAWB not found"),
    ):
        resp = authed_owner.post(
            CONFIRM_URL,
            {"confirmation_token": str(action_log.confirmation_token), "confirmed": True},
            format="json",
        )
    assert resp.status_code == 200
    assert resp.data["state"] == MessageState.FAILED
    action_log.refresh_from_db()
    assert action_log.status == ActionLogStatus.FAILED
    assert "MAWB not found" in action_log.error_message


@pytest.mark.django_db
def test_unauthenticated_request_denied():
    """Unauthenticated requests to the chat endpoint must return 401."""
    client = APIClient()
    resp = client.post(CHAT_URL, {"message": "hello"}, format="json")
    assert resp.status_code == 401
