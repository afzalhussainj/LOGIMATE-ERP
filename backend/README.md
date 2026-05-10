# LOGIMATE Backend Foundation (Phase 1: Authentication)

Production-ready multi-tenant SaaS backend foundation using Django + DRF + PostgreSQL.

This phase fully implements secure cookie-based authentication (login, refresh, logout, me) and scaffolds tenant/module/RBAC/platform-admin structure for future expansion.

## Technology choices

- Python: 3.12 (current stable baseline)
- Django: 5.0 LTS line (`>=5.0,<5.1`)
- Django REST Framework: current stable
- Database: PostgreSQL 16
- JWT: SimpleJWT with refresh rotation + blacklist
- API docs: drf-spectacular (OpenAPI + Swagger UI)
- Quality: Ruff + Black + MyPy + pre-commit
- Testing: pytest + pytest-django

## Project structure

```text
backend/
	config/
		settings.py
		urls.py
	apps/
		common/
		members/
		tenants/
		rbac/
		platform/
	tests/
	docker-compose.yml
	Dockerfile
	pyproject.toml
```

## Implemented endpoints

### Health
- GET `/api/v1/health`

### Auth
- GET `/api/v1/auth/csrf` (sets CSRF cookie)
- POST `/api/v1/auth/login`
- POST `/api/v1/auth/refresh`
- POST `/api/v1/auth/logout`
- GET `/api/v1/auth/me`

### Platform admin namespace (scaffolded, protected)
- GET/POST `/api/v1/platform/tenants`
- GET/PATCH `/api/v1/platform/tenants/{id}`
- GET/PATCH `/api/v1/platform/tenants/{id}/modules`
- POST `/api/v1/platform/users`
- GET `/api/v1/platform/modules`

## Security model (cookie-based JWT)

### Refresh token cookie
- Name: `refresh_token`
- HttpOnly: true
- Path: `REFRESH_COOKIE_PATH` (default prefix `/api/v1/auth` so both `/api/v1/auth/refresh` and `/api/v1/auth/refresh/` receive the cookie)
- Rotation: enabled
- Blacklist after rotation: enabled

### Access token cookie
- Name: `access_token`
- HttpOnly: true
- Path: `/api/v1/`
- Short TTL: configurable (default 15 min)

### Cookie policy flags
Controlled by `.env`:
- `SECURE_COOKIES`: true in production (HTTPS required)
- `COOKIE_SAMESITE`:
	- `Lax` for same-site frontend/backend (recommended)
	- `None` for cross-site deployments (must also set `SECURE_COOKIES=True`)

### CSRF protection

For state-changing cookie-authenticated requests:

1. Frontend calls GET `/api/v1/auth/csrf` with credentials included.
2. Backend sets `csrftoken` cookie.
3. Frontend sends header `X-CSRFToken: <csrftoken>` on POST/PATCH/PUT/DELETE.

## Frontend integration

Use credentials in requests:

- `fetch(..., { credentials: "include" })`
- `axios({ withCredentials: true })`

Login response returns session payload for immediate app routing (no JS token storage needed).

## Session payload shape

```json
{
	"user": {
		"id": 1,
		"email": "owner@acme-logistics.com",
		"first_name": "John",
		"last_name": "Smith",
		"full_name": "John Smith",
		"account_type": "TENANT_OWNER"
	},
	"tenant": {
		"id": 1,
		"name": "ACME Logistics",
		"slug": "acme-logistics"
	},
	"enabled_modules": [
		{
			"id": 1,
			"key": "air_import",
			"label": "Air Import",
			"description": "Air freight import management"
		}
	],
	"roles": ["Admin"],
	"permissions": ["air_import.transactions.read"]
}
```

For `PLATFORM_OWNER`:
- `tenant = null`
- `enabled_modules = []`

## Local setup with Docker

**Full stack (Postgres + API + React UI)** from the **repository root**:

1. `cp backend/.env.example backend/.env` (optional)
2. `docker compose up --build`
3. `docker compose exec api python manage.py bootstrap`

**API + database only** (this directory):

1. `cp .env.example .env`
2. `docker compose up --build`
3. `docker compose exec api python manage.py bootstrap`

API base: `http://localhost:8000/api/v1/`

Swagger: `http://localhost:8000/api/v1/docs/`

## Bootstrap users

Created by `bootstrap` command:

- Platform owner:
	- Email: `admin@logimate.com`
	- Password: `admin123`
- Tenant owner:
	- Email: `owner@acme-logistics.com`
	- Password: `owner123`
- Tenant user:
	- Email: `user@acme-logistics.com`
	- Password: `user123`

## Account types

- `PLATFORM_OWNER`
- `TENANT_OWNER`
- `TENANT_USER`

Platform endpoints are restricted to `PLATFORM_OWNER` only.

## Quality and tests

- Format: `black .`
- Lint: `ruff check .`
- Type-check: `mypy apps/`
- Tests: `pytest`

Pre-commit hooks are configured in `.pre-commit-config.yaml`.

## Environment variables

See `.env.example` for full reference. Key variables:

- `DEBUG`
- `SECRET_KEY`
- `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`
- `CORS_ALLOWED_ORIGINS`
- `SECURE_COOKIES`
- `COOKIE_SAMESITE`
- `ACCESS_TOKEN_LIFETIME_MINUTES`
- `REFRESH_TOKEN_LIFETIME_DAYS`

## Notes for production

- Set `DEBUG=False`
- Use strong `SECRET_KEY`
- Use HTTPS and `SECURE_COOKIES=True`
- If cross-site frontend/backend: set `COOKIE_SAMESITE=None` and secure transport
- Restrict `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`
