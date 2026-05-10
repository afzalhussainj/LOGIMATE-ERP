# Backend modules (overview)

| Django app | Responsibility |
|------------|----------------|
| `apps.tenants` | Tenant and tenant settings (theme, currency, fiscal year). |
| `apps.rbac` | Roles, permissions, user–role assignments. |
| `apps.foundation` | Branches, currencies, exchange rates, parties, jobs. |
| `apps.accounts` | Chart of accounts, journals, vouchers, ledger, accounting audit log. |
| `apps.opfinance` | Invoices, expenses, profitability aggregation. |
| `apps.reporting` | Financial & operational report endpoints, tenant audit log, dashboard summary. |
| `apps.air_import` / `air_export` / `sea_*` / `trucking` / `warehouse` | Domain modules with tenant-scoped viewsets. |

API routes are composed under versioned URL configs (`backend/config/urls.py` and app `urls.py` files).
