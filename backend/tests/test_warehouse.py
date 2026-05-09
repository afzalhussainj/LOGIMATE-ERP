"""Warehouse stock and API behavior."""

from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from rest_framework import status
from rest_framework.test import APIClient

from apps.foundation.models import Currency, Job, JobModuleType, JobStatus, Party, TradeDirection
from apps.members.models import User
from apps.tenants.models import Tenant
from apps.warehouse.models import (
    WarehouseAdjustmentDirection,
    WarehouseDamageLossKind,
    WarehouseDocumentStatus,
    WarehouseLocation,
    WarehouseMovement,
    WarehouseMovementKind,
    WarehouseMovementReferenceKind,
    WarehouseStockBalance,
)


@pytest.fixture
def curr_usd(db, tenant):
    return Currency.objects.create(tenant=tenant, code="USD", name="US Dollar", decimal_places=2)


@pytest.fixture
def cust_party(db, tenant, curr_usd):
    return Party.objects.create(
        tenant=tenant,
        code="C-WH",
        display_name="WH Customer",
        party_role_keys=["customer"],
        financial_classification="debtor_local",
        currency=curr_usd,
    )


@pytest.fixture
def wh_job(db, tenant, cust_party):
    return Job.objects.create(
        tenant=tenant,
        job_no="WH-JOB-TEST",
        module_type=JobModuleType.WAREHOUSE,
        direction=TradeDirection.IMPORT,
        primary_customer=cust_party,
        status=JobStatus.OPEN,
        origin="",
        destination="",
    )


@pytest.fixture
def loc_a(db, tenant):
    return WarehouseLocation.objects.create(tenant=tenant, location_code="RACK-A1", rack="A", zone="Z1", area="Ground")


@pytest.fixture
def loc_b(db, tenant):
    return WarehouseLocation.objects.create(tenant=tenant, location_code="RACK-B1", rack="B", zone="Z2", area="Ground")


@pytest.fixture
def tenant_b(db):
    return Tenant.objects.create(name="Other Tenant", slug="other-wh-test", is_active=True, contact_email="o@t.com")


@pytest.fixture
def tenant_b_owner(db, tenant_b):
    return User.objects.create_user(
        email="owner-other-wh@test.com",
        username="owner_other_wh",
        password="pass12345",
        account_type="TENANT_OWNER",
        tenant=tenant_b,
        first_name="Other",
        last_name="Owner",
    )


@pytest.mark.django_db
def test_inward_post_increases_stock(api_client, tenant_owner, wh_job, loc_a):
    api_client.force_authenticate(user=tenant_owner)

    res = api_client.post(
        "/api/v1/tenant/warehouse/inwards/",
        {
            "job": wh_job.id,
            "bill_reference": "HBL-001",
            "inward_date": "2026-01-10",
            "lines": [
                {
                    "description_create": "Widgets",
                    "quantity": "10",
                    "location": loc_a.id,
                    "packages": 2,
                }
            ],
        },
        format="json",
    )
    assert res.status_code == status.HTTP_201_CREATED
    inward_id = res.data["id"]

    post_r = api_client.post(f"/api/v1/tenant/warehouse/inwards/{inward_id}/post_document/", {}, format="json")
    assert post_r.status_code == status.HTTP_200_OK
    assert post_r.data["status"] == WarehouseDocumentStatus.POSTED

    bal = WarehouseStockBalance.objects.get(job=wh_job, location=loc_a)
    assert bal.quantity_total == Decimal("10")
    assert bal.quantity_available == Decimal("10")
    assert bal.quantity_remaining == Decimal("10")


@pytest.mark.django_db
def test_outward_partial_then_over_release(api_client, tenant_owner, wh_job, loc_a):
    api_client.force_authenticate(user=tenant_owner)

    inward_res = api_client.post(
        "/api/v1/tenant/warehouse/inwards/",
        {
            "job": wh_job.id,
            "inward_date": "2026-01-11",
            "lines": [{"description_create": "Bolts", "quantity": "10", "location": loc_a.id}],
        },
        format="json",
    )
    assert inward_res.status_code == status.HTTP_201_CREATED
    api_client.post(f"/api/v1/tenant/warehouse/inwards/{inward_res.data['id']}/post_document/", {}, format="json")

    item_id = inward_res.data["lines"][0]["warehouse_item"]

    out1 = api_client.post(
        "/api/v1/tenant/warehouse/outwards/",
        {
            "job": wh_job.id,
            "outward_date": "2026-01-12",
            "lines": [{"warehouse_item": item_id, "location": loc_a.id, "quantity": "4"}],
        },
        format="json",
    )
    assert out1.status_code == status.HTTP_201_CREATED
    api_client.post(f"/api/v1/tenant/warehouse/outwards/{out1.data['id']}/post_document/", {}, format="json")

    bal = WarehouseStockBalance.objects.get(job=wh_job, warehouse_item_id=item_id, location=loc_a)
    assert bal.quantity_total == Decimal("6")

    out_bad = api_client.post(
        "/api/v1/tenant/warehouse/outwards/",
        {
            "job": wh_job.id,
            "outward_date": "2026-01-13",
            "lines": [{"warehouse_item": item_id, "location": loc_a.id, "quantity": "100"}],
        },
        format="json",
    )
    assert out_bad.status_code == status.HTTP_201_CREATED
    bad_post = api_client.post(f"/api/v1/tenant/warehouse/outwards/{out_bad.data['id']}/post_document/", {}, format="json")
    assert bad_post.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_damage_loss_reduces_stock(api_client, tenant_owner, wh_job, loc_a):
    api_client.force_authenticate(user=tenant_owner)

    inward_res = api_client.post(
        "/api/v1/tenant/warehouse/inwards/",
        {
            "job": wh_job.id,
            "inward_date": "2026-02-01",
            "lines": [{"description_create": "Glass", "quantity": "20", "location": loc_a.id}],
        },
        format="json",
    )
    api_client.post(f"/api/v1/tenant/warehouse/inwards/{inward_res.data['id']}/post_document/", {}, format="json")
    item_id = inward_res.data["lines"][0]["warehouse_item"]

    dl = api_client.post(
        "/api/v1/tenant/warehouse/damage-losses/",
        {
            "job": wh_job.id,
            "warehouse_item": item_id,
            "location": loc_a.id,
            "kind": WarehouseDamageLossKind.DAMAGE,
            "quantity": "5",
            "remarks": "Dropped pallet",
            "recorded_date": "2026-02-02",
        },
        format="json",
    )
    assert dl.status_code == status.HTTP_201_CREATED

    bal = WarehouseStockBalance.objects.get(job=wh_job, warehouse_item_id=item_id, location=loc_a)
    assert bal.quantity_total == Decimal("15")


@pytest.mark.django_db
def test_transfer_moves_between_locations(api_client, tenant_owner, wh_job, loc_a, loc_b):
    api_client.force_authenticate(user=tenant_owner)

    inward_res = api_client.post(
        "/api/v1/tenant/warehouse/inwards/",
        {
            "job": wh_job.id,
            "inward_date": "2026-03-01",
            "lines": [{"description_create": "Crates", "quantity": "12", "location": loc_a.id}],
        },
        format="json",
    )
    api_client.post(f"/api/v1/tenant/warehouse/inwards/{inward_res.data['id']}/post_document/", {}, format="json")
    item_id = inward_res.data["lines"][0]["warehouse_item"]

    tf = api_client.post(
        "/api/v1/tenant/warehouse/transfers/",
        {
            "job": wh_job.id,
            "warehouse_item": item_id,
            "from_location": loc_a.id,
            "to_location": loc_b.id,
            "quantity": "7",
            "transfer_date": "2026-03-02",
        },
        format="json",
    )
    assert tf.status_code == status.HTTP_201_CREATED

    a = WarehouseStockBalance.objects.get(job=wh_job, warehouse_item_id=item_id, location=loc_a)
    b = WarehouseStockBalance.objects.get(job=wh_job, warehouse_item_id=item_id, location=loc_b)
    assert a.quantity_total == Decimal("5")
    assert b.quantity_total == Decimal("7")


@pytest.mark.django_db
def test_adjustment_creates_movement_and_sets_created_by(api_client, tenant_owner, wh_job, loc_a):
    api_client.force_authenticate(user=tenant_owner)

    inward_res = api_client.post(
        "/api/v1/tenant/warehouse/inwards/",
        {
            "job": wh_job.id,
            "inward_date": "2026-04-01",
            "lines": [{"description_create": "Spares", "quantity": "8", "location": loc_a.id}],
        },
        format="json",
    )
    api_client.post(f"/api/v1/tenant/warehouse/inwards/{inward_res.data['id']}/post_document/", {}, format="json")
    item_id = inward_res.data["lines"][0]["warehouse_item"]

    adj = api_client.post(
        "/api/v1/tenant/warehouse/adjustments/",
        {
            "job": wh_job.id,
            "warehouse_item": item_id,
            "location": loc_a.id,
            "direction": WarehouseAdjustmentDirection.INCREASE,
            "quantity": "2",
            "reason": "Cycle count correction",
            "adjustment_date": "2026-04-02",
        },
        format="json",
    )
    assert adj.status_code == status.HTTP_201_CREATED

    from apps.warehouse.models import WarehouseAdjustment

    row = WarehouseAdjustment.objects.get(pk=adj.data["id"])
    assert row.created_by_id == tenant_owner.id

    mv = WarehouseMovement.objects.filter(
        reference_kind=WarehouseMovementReferenceKind.ADJUSTMENT,
        reference_id=row.pk,
        kind=WarehouseMovementKind.ADJUSTMENT_UP,
    ).first()
    assert mv is not None
    assert mv.quantity == Decimal("2")


@pytest.mark.django_db
def test_movement_row_is_immutable(tenant_owner, wh_job, loc_a):
    client = APIClient()
    client.force_authenticate(user=tenant_owner)

    inward_res = client.post(
        "/api/v1/tenant/warehouse/inwards/",
        {
            "job": wh_job.id,
            "inward_date": "2026-05-01",
            "lines": [{"description_create": "X", "quantity": "1", "location": loc_a.id}],
        },
        format="json",
    )
    client.post(f"/api/v1/tenant/warehouse/inwards/{inward_res.data['id']}/post_document/", {}, format="json")

    mv = WarehouseMovement.objects.first()
    assert mv is not None
    mv.quantity = Decimal("99")
    with pytest.raises(ValidationError):
        mv.save()


@pytest.mark.django_db
def test_tenant_isolation_locations(api_client, tenant_b_owner, loc_a):
    api_client.force_authenticate(user=tenant_b_owner)
    res = api_client.get("/api/v1/tenant/warehouse/locations/")
    assert res.status_code == status.HTTP_200_OK
    rows = res.data.get("results", res.data)
    if isinstance(rows, dict):
        rows = []
    ids = {row["id"] for row in rows}
    assert loc_a.id not in ids


@pytest.mark.django_db
def test_stock_report_allows_read_only_user(api_client, tenant_user, tenant_owner, wh_job, loc_a):
    """Users with warehouse.read (and not necessarily .write) can open stock report."""

    from apps.rbac.models import Permission, Role, RolePermission, UserRole

    perm_r, _ = Permission.objects.get_or_create(
        key="warehouse.read",
        defaults={"description": "read", "module": None, "is_active": True},
    )
    role, _ = Role.objects.get_or_create(
        tenant=tenant_user.tenant,
        name="WH Report Viewer Test",
        defaults={"description": "", "is_system_role": False, "is_active": True},
    )
    RolePermission.objects.get_or_create(role=role, permission=perm_r)
    UserRole.objects.filter(user=tenant_user).delete()
    UserRole.objects.create(user=tenant_user, role=role)

    client_owner = APIClient()
    client_owner.force_authenticate(user=tenant_owner)
    inward_res = client_owner.post(
        "/api/v1/tenant/warehouse/inwards/",
        {
            "job": wh_job.id,
            "inward_date": "2026-06-01",
            "lines": [{"description_create": "Rep stock", "quantity": "3", "location": loc_a.id}],
        },
        format="json",
    )
    client_owner.post(f"/api/v1/tenant/warehouse/inwards/{inward_res.data['id']}/post_document/", {}, format="json")

    api_client.force_authenticate(user=tenant_user)
    rep = api_client.get("/api/v1/tenant/warehouse/reports/stock/", {"job": wh_job.id})
    assert rep.status_code == status.HTTP_200_OK
    assert "balances" in rep.data
    assert len(rep.data["balances"]) >= 1
