"""
Tests for Phase 15: AgentActionRegistry and permission preflight system.

Covers:
  1. Available actions filtered by RBAC permission
  2. Permission denied for unauthorized action (preflight)
  3. Missing required fields detected (field preflight)
  4. Confirmation requirement detected for sensitive actions
  5. Read-only actions do NOT require confirmation
  6. Create / update / post / cancel / status_change all require confirmation
"""

from __future__ import annotations

import pytest
from rest_framework.test import APIClient

from apps.chatbot.actions.agent_registry import AGENT_ACTION_REGISTRY
from apps.chatbot.actions.definitions import ActionCategory
from apps.members.models import User
from apps.rbac.models import Permission, Role, RolePermission, UserRole
from apps.tenants.models import Tenant

AVAILABLE_URL = "/api/v1/agent/actions/available/"


# ── Fixtures ────────────────────────────────────────────────────────── #


@pytest.fixture
def tenant(db):
    return Tenant.objects.create(
        name="AgentTest",
        slug="agent-test",
        is_active=True,
        contact_email="agent@test.com",
    )


@pytest.fixture
def owner(db, tenant):
    return User.objects.create_user(
        email="owner@agent.test",
        username="agent_owner",
        password="pass",
        account_type="TENANT_OWNER",
        tenant=tenant,
    )


@pytest.fixture
def regular_user(db, tenant):
    return User.objects.create_user(
        email="user@agent.test",
        username="agent_user",
        password="pass",
        account_type="TENANT_USER",
        tenant=tenant,
    )


@pytest.fixture
def platform_owner(db):
    return User.objects.create_user(
        email="platform@agent.test",
        username="agent_platform",
        password="pass",
        account_type="PLATFORM_OWNER",
    )


def _grant_permissions(tenant, user, *perm_keys: str):
    """Helper: create permissions + role + assign to user."""
    chatbot_perm, _ = Permission.objects.get_or_create(
        key="chatbot.chat.use",
        defaults={"description": "Use chatbot", "is_active": True},
    )
    role, _ = Role.objects.get_or_create(
        tenant=tenant, name=f"role_{user.pk}", defaults={"is_active": True}
    )
    RolePermission.objects.get_or_create(role=role, permission=chatbot_perm)
    UserRole.objects.get_or_create(user=user, role=role)
    for key in perm_keys:
        perm, _ = Permission.objects.get_or_create(
            key=key, defaults={"description": key, "is_active": True}
        )
        RolePermission.objects.get_or_create(role=role, permission=perm)
    return user


# ── Test 1: Available actions filtered by permission ─────────────────── #


@pytest.mark.django_db
def test_available_actions_filtered_by_permission(tenant, regular_user):
    """User with only foundation.jobs.read sees job-related read actions only."""
    _grant_permissions(tenant, regular_user, "foundation.jobs.read")
    client = APIClient()
    client.force_authenticate(user=regular_user)

    resp = client.get(AVAILABLE_URL)

    assert resp.status_code == 200
    keys = {a["action_key"] for a in resp.data["actions"]}

    # Should see job read actions
    assert "get_job_summary" in keys
    assert "generate_job_status_report" in keys

    # Should NOT see actions requiring other permissions
    assert "create_air_import_hawb" not in keys
    assert "post_voucher" not in keys
    assert "create_invoice" not in keys

    assert resp.data["count"] == len(resp.data["actions"])


# ── Test 2: Permission denied for unauthorized action ─────────────────── #


@pytest.mark.django_db
def test_permission_denied_for_unauthorized_action(tenant, regular_user):
    """preflight check_permissions returns denied when user lacks the required perm."""
    # Grant only chatbot.chat.use — no air_import.write
    _grant_permissions(tenant, regular_user)

    result = AGENT_ACTION_REGISTRY.check_permissions(
        regular_user, "create_air_import_hawb"
    )

    assert result["allowed"] is False
    assert result["missing_permission"] == "air_import.write"
    assert "air_import.write" in result["reason"]


# ── Test 3: Missing required fields detected ─────────────────────────── #


@pytest.mark.django_db
def test_missing_required_fields_detected():
    """Field preflight returns the missing required fields without touching the DB."""
    # Provide only mawb_no — missing consignee_name, weight, pieces
    payload = {"mawb_no": "MH-2024-001"}

    result = AGENT_ACTION_REGISTRY.check_required_fields(
        "create_air_import_hawb", payload
    )

    assert result["valid"] is False
    missing_names = {f["name"] for f in result["missing_fields"]}
    assert "consignee_name" in missing_names
    assert "weight" in missing_names
    assert "pieces" in missing_names
    # mawb_no was provided — must NOT be in missing list
    assert "mawb_no" not in missing_names


# ── Test 4: Confirmation requirement for sensitive actions ────────────── #


@pytest.mark.django_db
def test_confirmation_required_for_sensitive_action():
    """create_air_import_hawb is a CREATE — confirmation_required must be True."""
    action = AGENT_ACTION_REGISTRY.get("create_air_import_hawb")
    assert action is not None
    assert action.confirmation_required is True
    assert action.category == ActionCategory.CREATE


# ── Test 5: Read-only action does NOT require confirmation ────────────── #


@pytest.mark.django_db
def test_read_only_action_does_not_require_confirmation():
    """get_job_summary and get_job_profitability are READ_ONLY — no confirmation."""
    for key in ("get_job_summary", "get_job_profitability",
                "generate_ledger_report", "generate_job_status_report",
                "generate_invoice_history_report"):
        action = AGENT_ACTION_REGISTRY.get(key)
        assert action is not None, f"{key} not in registry"
        assert action.confirmation_required is False, (
            f"{key} should not require confirmation (category={action.category})"
        )


# ── Test 6: Create / update / post / cancel categories require confirmation #


@pytest.mark.django_db
def test_all_mutating_categories_require_confirmation():
    """
    Every registered sensitive action must require confirmation.
    Verifies the rule is enforced via ActionCategory, not per-action flags.
    """
    no_confirm = {ActionCategory.READ_ONLY, ActionCategory.REPORT_GENERATION}
    for action in AGENT_ACTION_REGISTRY.all():
        if action.category in no_confirm:
            assert action.confirmation_required is False, (
                f"{action.action_key} ({action.category}) should NOT require confirmation"
            )
        else:
            assert action.confirmation_required is True, (
                f"{action.action_key} ({action.category}) SHOULD require confirmation"
            )
