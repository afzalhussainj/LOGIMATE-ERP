"""
Bootstrap management command to seed initial data.
Creates platform owner, sample tenant, tenant owner, modules, and entitlements.
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.members.models import User
from apps.rbac.models import Permission, Role, RolePermission, UserRole
from apps.tenants.models import Module, Tenant, TenantModuleEntitlement


class Command(BaseCommand):
    help = "Bootstrap the database with initial data for development and testing"

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Delete all existing data before bootstrapping",
        )

    def handle(self, *args, **options):
        """Execute the bootstrap command."""
        if options["reset"]:
            self.stdout.write(self.style.WARNING("Resetting database..."))
            self.reset_database()

        self.stdout.write(self.style.SUCCESS("Starting bootstrap process..."))

        with transaction.atomic():
            # Create modules
            modules = self.create_modules()

            # Create platform owner
            platform_owner = self.create_platform_owner()

            # Create sample tenant
            tenant = self.create_tenant()

            # Create tenant owner
            tenant_owner = self.create_tenant_owner(tenant)

            # Create tenant user
            tenant_user = self.create_tenant_user(tenant)

            # Enable modules for tenant
            self.create_tenant_entitlements(tenant, modules)

            # Create sample permissions and roles
            self.create_permissions_and_roles(tenant, modules, tenant_owner, tenant_user)

        self.stdout.write(self.style.SUCCESS("\n" + "=" * 80))
        self.stdout.write(self.style.SUCCESS("Bootstrap completed successfully!"))
        self.stdout.write(self.style.SUCCESS("=" * 80 + "\n"))

        self.stdout.write(self.style.SUCCESS("Platform Owner Account:"))
        self.stdout.write(f"  Email: {platform_owner.email}")
        self.stdout.write(f"  Username: {platform_owner.username}")
        self.stdout.write("  Password: admin123\n")

        self.stdout.write(self.style.SUCCESS("Tenant: " + tenant.name))
        self.stdout.write(f"  Slug: {tenant.slug}\n")

        self.stdout.write(self.style.SUCCESS("Tenant Owner Account:"))
        self.stdout.write(f"  Email: {tenant_owner.email}")
        self.stdout.write(f"  Username: {tenant_owner.username}")
        self.stdout.write("  Password: owner123\n")

        self.stdout.write(self.style.SUCCESS("Tenant User Account:"))
        self.stdout.write(f"  Email: {tenant_user.email}")
        self.stdout.write(f"  Username: {tenant_user.username}")
        self.stdout.write("  Password: user123\n")

        self.stdout.write(self.style.SUCCESS("Enabled Modules:"))
        for module in modules:
            self.stdout.write(f"  - {module.label} ({module.key})")

        self.stdout.write("\n" + self.style.SUCCESS("API endpoints:"))
        self.stdout.write("  Health: http://localhost:8000/api/v1/health")
        self.stdout.write("  Login: http://localhost:8000/api/v1/auth/login")
        self.stdout.write("  Me: http://localhost:8000/api/v1/auth/me")
        self.stdout.write("  Swagger: http://localhost:8000/api/v1/docs/")

    def reset_database(self):
        """Delete all data from the database."""
        User.objects.all().delete()
        Tenant.objects.all().delete()
        Module.objects.all().delete()
        Permission.objects.all().delete()
        self.stdout.write(self.style.SUCCESS("Database reset complete"))

    def create_modules(self):
        """Create sample modules."""
        self.stdout.write("Creating modules...")

        modules_data = [
            {
                "key": "air_import",
                "label": "Air Import",
                "description": "Air freight import management",
            },
            {
                "key": "air_export",
                "label": "Air Export",
                "description": "Air freight export management",
            },
            {
                "key": "sea_import",
                "label": "Sea Import",
                "description": "Ocean freight import management",
            },
            {
                "key": "sea_export",
                "label": "Sea Export",
                "description": "Ocean freight export management",
            },
            {
                "key": "warehousing",
                "label": "Warehousing",
                "description": "Warehouse and inventory management",
            },
            {
                "key": "customs",
                "label": "Customs",
                "description": "Customs clearance management",
            },
            {
                "key": "custom_clearance",
                "label": "Custom Clearance",
                "description": "Record clearance references and job sheets (tracking — no filing)",
            },
            {
                "key": "trucking",
                "label": "Trucking",
                "description": "Road transport, vehicles, drivers, and trip execution",
            },
        ]

        modules = []
        for data in modules_data:
            module, created = Module.objects.get_or_create(
                key=data["key"],
                defaults={
                    "label": data["label"],
                    "description": data["description"],
                    "is_active": True,
                },
            )
            modules.append(module)
            status = "created" if created else "already exists"
            self.stdout.write(f"  Module '{module.label}' {status}")

        return modules

    def create_platform_owner(self):
        """Create a platform owner user."""
        self.stdout.write("Creating platform owner...")

        user, created = User.objects.get_or_create(
            email="admin@logimate.com",
            defaults={
                "username": "admin",
                "account_type": "PLATFORM_OWNER",
                "first_name": "Platform",
                "last_name": "Admin",
                "is_active": True,
                "is_staff": True,
            },
        )

        if created:
            user.set_password("admin123")
            user.save()
            self.stdout.write(f"  Platform owner '{user.email}' created")
        else:
            self.stdout.write(f"  Platform owner '{user.email}' already exists")

        return user

    def create_tenant(self):
        """Create a sample tenant."""
        self.stdout.write("Creating tenant...")

        tenant, created = Tenant.objects.get_or_create(
            slug="acme-logistics",
            defaults={
                "name": "ACME Logistics",
                "is_active": True,
                "contact_email": "contact@acme-logistics.com",
                "contact_phone": "+1-555-0100",
            },
        )

        status = "created" if created else "already exists"
        self.stdout.write(f"  Tenant '{tenant.name}' {status}")

        return tenant

    def create_tenant_owner(self, tenant):
        """Create a tenant owner user."""
        self.stdout.write("Creating tenant owner...")

        user, created = User.objects.get_or_create(
            email="owner@acme-logistics.com",
            defaults={
                "username": "owner",
                "account_type": "TENANT_OWNER",
                "tenant": tenant,
                "first_name": "John",
                "last_name": "Smith",
                "is_active": True,
            },
        )

        if created:
            user.set_password("owner123")
            user.save()
            self.stdout.write(f"  Tenant owner '{user.email}' created")
        else:
            self.stdout.write(f"  Tenant owner '{user.email}' already exists")

        return user

    def create_tenant_user(self, tenant):
        """Create a tenant user."""
        self.stdout.write("Creating tenant user...")

        user, created = User.objects.get_or_create(
            email="user@acme-logistics.com",
            defaults={
                "username": "jane_doe",
                "account_type": "TENANT_USER",
                "tenant": tenant,
                "first_name": "Jane",
                "last_name": "Doe",
                "is_active": True,
            },
        )

        if created:
            user.set_password("user123")
            user.save()
            self.stdout.write(f"  Tenant user '{user.email}' created")
        else:
            self.stdout.write(f"  Tenant user '{user.email}' already exists")

        return user

    def create_tenant_entitlements(self, tenant, modules):
        """Enable modules for the tenant."""
        self.stdout.write("Creating tenant module entitlements...")

        # Enable first 3 modules for demo tenant
        enabled_modules = modules[:3]

        for module in enabled_modules:
            entitlement, created = TenantModuleEntitlement.objects.get_or_create(
                tenant=tenant,
                module=module,
                defaults={"enabled": True},
            )
            status = "created" if created else "already exists"
            self.stdout.write(f"  Entitlement for '{module.label}' {status}")

    def create_permissions_and_roles(self, tenant, modules, tenant_owner, tenant_user):
        """Create sample permissions and roles for the tenant."""
        self.stdout.write("Creating permissions and roles...")

        # Create sample permissions
        permissions_data = [
            ("air_import.read", "View Air Import (MAWB, HAWB, manifest, delivery orders, amendments)", modules[0]),
            ("air_import.write", "Create/update Air Import MAWB/HAWB and operational documents", modules[0]),
            ("air_export.read", "View Air Export (MAWB, HAWB, documents, commission preview)", modules[1]),
            ("air_export.write", "Create/update Air Export MAWB/HAWB and operational documents", modules[1]),
            ("sea_import.read", "View Sea Import (booking, MBL/HBL, containers, delivery orders)", modules[2]),
            ("sea_import.write", "Create/update Sea Import bookings and shipment documents", modules[2]),
            ("sea_export.read", "View Sea Export (booking, MBL/HBL, containers, load plans)", modules[3]),
            ("sea_export.write", "Create/update Sea Export bookings, BLs, load plans, and documents", modules[3]),
            ("custom_clearance.read", "View clearance job sheets and recorded GD references", modules[6]),
            ("custom_clearance.write", "Create/update clearance records (duty, challans, costing)", modules[6]),
            ("foundation.parties.read", "View party master", None),
            ("foundation.parties.write", "Create/update party master", None),
            ("foundation.currencies.read", "View currencies and exchange rates", None),
            ("foundation.currencies.write", "Manage currencies and exchange rates", None),
            ("foundation.jobs.read", "View jobs", None),
            ("foundation.jobs.write", "Create and update jobs", None),
            ("accounts.chart.read", "View chart of accounts", None),
            ("accounts.chart.write", "Manage chart of accounts", None),
            ("accounts.voucher.read", "View vouchers", None),
            ("accounts.voucher.write", "Create and edit draft vouchers", None),
            ("accounts.voucher.post", "Post and reverse vouchers", None),
            ("accounts.reports.read", "View ledger and trial balance", None),
            ("reporting.read", "View dashboards and cross-module operational/financial reports", None),
            ("accounts.cheque.read", "View cheques", None),
            ("accounts.cheque.write", "Manage cheques", None),
            ("accounts.config.read", "View accounting configuration", None),
            ("accounts.config.write", "Update accounting configuration", None),
            ("opfinance.expense.read", "View operational expenses", None),
            ("opfinance.expense.write", "Create/update operational expenses", None),
            ("opfinance.expense.post", "Post/cancel operational expenses", None),
            ("opfinance.invoice.read", "View operational invoices", None),
            ("opfinance.invoice.write", "Create/update operational invoices", None),
            ("opfinance.invoice.post", "Post/cancel operational invoices", None),
            ("opfinance.debit_note.read", "View customer debit notes", None),
            ("opfinance.debit_note.write", "Create/update customer debit notes", None),
            ("opfinance.debit_note.post", "Post/cancel customer debit notes", None),
            ("opfinance.credit_note.read", "View customer credit notes", None),
            ("opfinance.credit_note.write", "Create/update customer credit notes", None),
            ("opfinance.credit_note.post", "Post/cancel customer credit notes", None),
            ("opfinance.profitability.read", "View job profitability aggregates", None),
            ("warehouse.read", "View warehouse locations, stock, movements, and reports", modules[4]),
            ("warehouse.write", "Create/update warehouse inward/outward, transfers, adjustments", modules[4]),
            ("trucking.read", "View trucking vehicles, drivers, trips, and reports", modules[7]),
            ("trucking.write", "Create/update trucking master data, trips, and delivery confirmation", modules[7]),
            ("chatbot.chat.use", "Use the AI chatbot assistant for ERP operations", None),
        ]

        permissions = []
        for key, description, module in permissions_data:
            permission, created = Permission.objects.get_or_create(
                key=key,
                defaults={"description": description, "module": module, "is_active": True},
            )
            permissions.append(permission)
            status = "created" if created else "already exists"
            self.stdout.write(f"  Permission '{permission.key}' {status}")

        # Create sample roles
        admin_role, created = Role.objects.get_or_create(
            tenant=tenant,
            name="Admin",
            defaults={
                "description": "Full access to all tenant features",
                "is_system_role": True,
                "is_active": True,
            },
        )
        status = "created" if created else "already exists"
        self.stdout.write(f"  Role '{admin_role.name}' {status}")

        viewer_role, created = Role.objects.get_or_create(
            tenant=tenant,
            name="Viewer",
            defaults={
                "description": "Read-only access to tenant features",
                "is_system_role": True,
                "is_active": True,
            },
        )
        status = "created" if created else "already exists"
        self.stdout.write(f"  Role '{viewer_role.name}' {status}")

        admin_role.role_permissions.all().delete()
        viewer_role.role_permissions.all().delete()

        for perm in permissions:
            RolePermission.objects.get_or_create(role=admin_role, permission=perm)

        read_permissions = [
            p for p in permissions if p.key.endswith(".read") or p.key == "chatbot.chat.use"
        ]
        for perm in read_permissions:
            RolePermission.objects.get_or_create(role=viewer_role, permission=perm)

        UserRole.objects.get_or_create(user=tenant_owner, role=admin_role)
        UserRole.objects.get_or_create(user=tenant_user, role=viewer_role)

        self.stdout.write("  Role-permission assignments synced")
