import pytest
from rest_framework import status

from apps.foundation.models import Currency, Job, JobStatus, Party
from apps.rbac.models import Permission, Role, UserRole
from apps.tenants.models import Tenant


@pytest.fixture
def foundation_permissions(db):
    keys = [
        "foundation.parties.read",
        "foundation.parties.write",
        "foundation.currencies.read",
        "foundation.currencies.write",
        "foundation.jobs.read",
        "foundation.jobs.write",
    ]
    perms = []
    for key in keys:
        p, _ = Permission.objects.get_or_create(key=key, defaults={"description": key})
        perms.append(p)
    return perms


@pytest.fixture
def tenant_user_with_foundation_access(db, tenant_user, tenant, foundation_permissions):
    role, _ = Role.objects.get_or_create(
        tenant=tenant,
        name="Foundation Editor",
        defaults={"description": "Foundation access", "is_active": True},
    )
    role.role_permissions.all().delete()
    role.role_permissions.create(permission=Permission.objects.get(key="foundation.parties.read"))
    role.role_permissions.create(permission=Permission.objects.get(key="foundation.parties.write"))
    role.role_permissions.create(
        permission=Permission.objects.get(key="foundation.currencies.read")
    )
    role.role_permissions.create(
        permission=Permission.objects.get(key="foundation.currencies.write")
    )
    role.role_permissions.create(permission=Permission.objects.get(key="foundation.jobs.read"))
    role.role_permissions.create(permission=Permission.objects.get(key="foundation.jobs.write"))
    UserRole.objects.get_or_create(user=tenant_user, role=role)
    return tenant_user


@pytest.fixture
def tenant_currency(db, tenant, tenant_owner):
    from apps.foundation.models import Currency

    return Currency.objects.create(tenant=tenant, code="USD", name="US Dollar", decimal_places=2)


@pytest.fixture
def tenant_party(db, tenant, tenant_currency):
    return Party.objects.create(
        tenant=tenant,
        code="CUST001",
        display_name="ACME Customer",
        legal_name="ACME Customer LLC",
        party_role_keys=["customer"],
        financial_classification="debtor_local",
        currency=tenant_currency,
    )


@pytest.mark.django_db
def test_party_creation_list_update_soft_delete(
    api_client, tenant_user_with_foundation_access, tenant_currency
):
    api_client.force_authenticate(user=tenant_user_with_foundation_access)

    create_payload = {
        "code": "PARTY001",
        "display_name": "Global Shipper",
        "legal_name": "Global Shipper Inc",
        "party_role_keys": ["shipper", "customer"],
        "financial_classification": "debtor_foreign",
        "currency": tenant_currency.id,
        "email": "ops@shipper.test",
        "is_active": True,
    }

    create_res = api_client.post(
        "/api/v1/tenant/foundation/parties/", create_payload, format="json"
    )
    assert create_res.status_code == status.HTTP_201_CREATED
    party_id = create_res.data["id"]

    list_res = api_client.get("/api/v1/tenant/foundation/parties/")
    assert list_res.status_code == status.HTTP_200_OK
    assert list_res.data["count"] >= 1

    patch_res = api_client.patch(
        f"/api/v1/tenant/foundation/parties/{party_id}/",
        {"display_name": "Global Shipper Updated"},
        format="json",
    )
    assert patch_res.status_code == status.HTTP_200_OK
    assert patch_res.data["display_name"] == "Global Shipper Updated"

    del_res = api_client.delete(f"/api/v1/tenant/foundation/parties/{party_id}/")
    assert del_res.status_code == status.HTTP_204_NO_CONTENT

    assert Party.objects.get(id=party_id).is_active is False


@pytest.mark.django_db
def test_tenant_isolation_for_parties(
    api_client, tenant_user_with_foundation_access, tenant_currency
):
    api_client.force_authenticate(user=tenant_user_with_foundation_access)

    tenant2 = Tenant.objects.create(name="Another Tenant", slug="another-tenant")
    foreign_currency = Currency.objects.create(
        tenant=tenant2, code="EUR", name="Euro", decimal_places=2
    )

    res = api_client.post(
        "/api/v1/tenant/foundation/parties/",
        {
            "code": "X-FOREIGN",
            "display_name": "Should Fail",
            "party_role_keys": ["customer"],
            "financial_classification": "debtor_local",
            "currency": foreign_currency.id,
        },
        format="json",
    )
    assert res.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_job_number_uniqueness_and_creation(
    api_client, tenant_user_with_foundation_access, tenant_party
):
    api_client.force_authenticate(user=tenant_user_with_foundation_access)

    payload = {
        "module_type": "air_import",
        "direction": "import",
        "primary_customer": tenant_party.id,
        "shipper": tenant_party.id,
        "consignee": tenant_party.id,
        "origin": "DXB",
        "destination": "KHI",
    }

    r1 = api_client.post("/api/v1/tenant/foundation/jobs/", payload, format="json")
    r2 = api_client.post("/api/v1/tenant/foundation/jobs/", payload, format="json")

    assert r1.status_code == status.HTTP_201_CREATED
    assert r2.status_code == status.HTTP_201_CREATED
    assert r1.data["job_no"] != r2.data["job_no"]


@pytest.mark.django_db
def test_invalid_tenant_access_forbidden(api_client, platform_owner, tenant_party):
    api_client.force_authenticate(user=platform_owner)

    res = api_client.get("/api/v1/tenant/foundation/parties/")
    assert res.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
def test_status_transition_validation(api_client, tenant_user_with_foundation_access, tenant_party):
    api_client.force_authenticate(user=tenant_user_with_foundation_access)

    create_res = api_client.post(
        "/api/v1/tenant/foundation/jobs/",
        {
            "module_type": "air_export",
            "direction": "export",
            "primary_customer": tenant_party.id,
        },
        format="json",
    )
    assert create_res.status_code == status.HTTP_201_CREATED
    job_id = create_res.data["id"]

    invalid = api_client.post(
        f"/api/v1/tenant/foundation/jobs/{job_id}/transition/",
        {"status": JobStatus.CLOSED},
        format="json",
    )
    assert invalid.status_code == status.HTTP_400_BAD_REQUEST

    ok_open = api_client.post(
        f"/api/v1/tenant/foundation/jobs/{job_id}/transition/",
        {"status": JobStatus.OPEN},
        format="json",
    )
    assert ok_open.status_code == status.HTTP_200_OK
    assert ok_open.data["status"] == JobStatus.OPEN

    history = api_client.get(f"/api/v1/tenant/foundation/jobs/{job_id}/status_history/")
    assert history.status_code == status.HTTP_200_OK
    assert history.data["count"] >= 1


@pytest.mark.django_db
def test_job_soft_delete_to_cancelled(api_client, tenant_user_with_foundation_access, tenant_party):
    api_client.force_authenticate(user=tenant_user_with_foundation_access)

    create_res = api_client.post(
        "/api/v1/tenant/foundation/jobs/",
        {
            "module_type": "warehouse",
            "direction": "import",
            "primary_customer": tenant_party.id,
        },
        format="json",
    )
    assert create_res.status_code == status.HTTP_201_CREATED
    job_id = create_res.data["id"]

    # move to open so cancellation is allowed by transition map
    api_client.post(
        f"/api/v1/tenant/foundation/jobs/{job_id}/transition/",
        {"status": JobStatus.OPEN},
        format="json",
    )

    res = api_client.delete(f"/api/v1/tenant/foundation/jobs/{job_id}/")
    assert res.status_code == status.HTTP_204_NO_CONTENT

    job = Job.objects.get(id=job_id)
    assert job.status == JobStatus.CANCELLED
