# API contracts (selected)

## Tenant settings — fiscal vs financial year

- **Database:** `TenantSettings` stores **`fiscal_year_start`** and **`fiscal_year_end`** as full calendar dates.
- **JSON read:** Responses include:
  - **`fiscal_year_start` / `fiscal_year_end`** — ISO dates (model fields).
  - **`financial_year_start` / `financial_year_end`** — read-only **MM-DD** strings derived from the fiscal dates (UI-friendly).
- **JSON write:** Clients should send **`financial_year_start`** and **`financial_year_end`** together as **MM-DD** strings; the serializer maps them onto `fiscal_*`. Sending **`fiscal_year_start` / `fiscal_year_end`** as full dates is also supported.

Canonical meaning is one financial period; naming differs for storage vs API ergonomics.

## List endpoints (tenant APIs)

Standard patterns:

- **Pagination:** `page`, `page_size` (where `PageNumberPagination` is enabled).
- **Search:** `search` query parameter (`SearchFilter`).
- **Ordering:** `ordering` query parameter (`OrderingFilter`).
- **Tenant scope:** Querysets filter by `request.user.tenant` (or `tenant_id`).
- **Permissions:** Module-specific `permission_classes` on each `ViewSet` / `APIView`.

Exchange rates (`/tenant/foundation/exchange-rates/`) support search on **`base_currency__code`** and **`quote_currency__code`**.
