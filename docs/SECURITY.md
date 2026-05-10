# Security notes (LOGIMATE)

## CSRF

- Django issues a **`csrftoken`** cookie.
- The SPA reads it via `getCsrfTokenFromCookie()` and sends **`X-CSRFToken`** on mutating requests (`frontend/src/utils/csrf.ts`, `frontend/src/api/client.ts`).
- Ensure login / refresh flows obtain cookies before POST/PATCH/DELETE.

## Cookies & JWT

- Auth uses **HTTP-only cookies** (`withCredentials: true` on Axios).
- **`SECURE_COOKIES`**, **`COOKIE_DOMAIN`**, **`COOKIE_SAMESITE`** must match deployment topology (see `docs/ENVIRONMENT.md`).

## Secrets

- Do not commit `.env` files with real secrets. Use `.env.example` as a template only.

## CORS

- **`CORS_ALLOWED_ORIGINS`** must list every browser origin that calls the API with credentials. Misconfiguration breaks login or appears as opaque CORS errors.

## Tenant isolation

- Tenant-scoped models filter by **`request.user.tenant`** (or `tenant_id`). Object-level checks must be enforced in **`get_queryset()`** and **`perform_*`** hooks; do not trust IDs from the client without verifying tenant ownership.

## Permissions

- Role-based checks live in `permission_classes` per view; combine with tenant filtering for defense in depth.
