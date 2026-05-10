# Phase 12 — Production hardening (summary)

## Implemented in this pass

- **Auth / cookies:** `REFRESH_COOKIE_PATH` is `/api/v1/auth` so refresh cookies are sent for both `/auth/refresh` and `/auth/refresh/`; `RefreshView` resolves the user from the **new** access token after rotation (avoids re-parsing a blacklisted refresh).
- **Sea import DO API:** `SeaImportDeliveryOrderSerializer` marks `consignee` optional at validation time; it is still defaulted from the HBL in `create()`.
- **Tests:** `test_auth` expectations updated for module objects; delivery-order and refresh flows fixed as above.
- **List API consistency:** Added `SearchFilter` + `ordering` where lists previously had only `OrderingFilter` (warehouse transfers / damage-loss / adjustments; sea export load plans & lines; sea import demurrage; clearance GD items & costing lines; air export document log).
- **Indexes:** `opfinance` migration adds composite `(tenant, status, document_date)` on **Invoice** and **Expense** for list and aging-style filters.
- **Naming contract:** `fiscal_year_*` (ISO dates, DB) vs `financial_year_*` (MM-DD, API convenience) documented in `docs/API_CONTRACTS.md`; frontend `TenantSettings` type documents both.
- **Frontend tests:** `src/api/client.test.ts` (CSRF cookie helper + `apiClient` defaults); existing `ProtectedRoute` tests remain the auth-guard baseline.
- **Security / env:** See `docs/SECURITY.md` and `docs/ENVIRONMENT.md` (CSRF header from client, cookie flags via env, CORS with credentials).

## Remaining limitations

- Not every legacy module report tab is fully bespoke UI; some air/sea “report” routes are pointers to shared **Reporting** + **Operational finance** (no fabricated numbers).
- **Unified audit** merges accounting + tenant audit in memory (fine for moderate volume); very large tenants may need server-side merge/pagination.
- **List API standardization** is applied across the gaps found in this audit; new viewsets should copy patterns from `FoundationPagination` + `SearchFilter` + `OrderingFilter` + tenant-scoped `get_queryset`.
- **Frontend** does not yet wrap every page in a single `QueryBoundary` component; critical paths use local loading/error/empty patterns.

## Verification commands (local)

```bash
# Backend
cd backend
USE_SQLITE=true python3 manage.py migrate
USE_SQLITE=true python3 -m pytest -q --no-cov
ruff check .   # repo-wide may have pre-existing findings; `ruff check apps/members/views.py …` for files you changed
black --check .
mypy .   # optional; may report existing gaps

# Frontend
cd frontend
npm run lint
npm run test
npm run build

# Docker (optional)
cd backend && docker compose config
```

## Manual setup

- Copy `backend/.env.example` → `.env`; set `SECRET_KEY`, DB, `CORS_ALLOWED_ORIGINS`, cookie flags.
- Copy `frontend/.env.example` → `.env`; set `VITE_API_BASE_URL`.
- Grant **`reporting.read`** (and module permissions) via bootstrap or tenant admin after pulling new code.
- Apply migrations on PostgreSQL before production deploy.
