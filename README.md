# LOGIMATE

Tenant-scoped logistics / finance platform (Django REST API + React/Vite SPA).

## Documentation

| Doc | Contents |
|-----|----------|
| [docs/ENVIRONMENT.md](docs/ENVIRONMENT.md) | Environment variables (backend, frontend, Docker). |
| [docs/API_CONTRACTS.md](docs/API_CONTRACTS.md) | Selected JSON contracts (e.g. fiscal/financial year). |
| [docs/SECURITY.md](docs/SECURITY.md) | CSRF, cookies, CORS, tenant isolation checklist. |
| [docs/PERFORMANCE.md](docs/PERFORMANCE.md) | Indexes and query patterns. |
| [docs/MODULES.md](docs/MODULES.md) | Django apps overview. |

## Prerequisites

- Python 3.10+ (see `backend/pyproject.toml`).
- Node.js 20+ recommended for the frontend.
- PostgreSQL for production-like local runs; SQLite optional for tests.

## Quick start

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env        # edit SECRET_KEY, DB, CORS
USE_SQLITE=true python3 manage.py migrate
USE_SQLITE=true python3 manage.py runserver
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env        # set VITE_API_BASE_URL (e.g. http://127.0.0.1:8000/api)
npm run dev
```

Opening the app from **another device** via your Mac’s LAN IP needs `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, cookie domain, and `VITE_API_BASE_URL` aligned — see **LAN / another device** in [docs/ENVIRONMENT.md](docs/ENVIRONMENT.md).

### Windows one-shot (optional)

From repo root, `scripts/setup.ps1` can bootstrap venv and `npm install` in `frontend`.

## Development commands

### Backend

| Command | Description |
|---------|-------------|
| `USE_SQLITE=true python3 manage.py migrate` | Apply migrations. |
| `USE_SQLITE=true python3 manage.py runserver` | Dev server. |
| `USE_SQLITE=true python3 -m pytest` | Tests. |
| `ruff check .` | Lint. |
| `black --check .` | Format check. |
| `mypy .` | Types (if configured). |

### Frontend

| Command | Description |
|---------|-------------|
| `npm run dev` | Vite dev server (port 5173). |
| `npm run build` | Production build. |
| `npm run lint` | ESLint. |
| `npm run test` | Vitest unit tests. |

### Docker (full app: API + UI + PostgreSQL)

From the **repository root**:

```bash
cp backend/.env.example backend/.env   # optional; edit SECRET_KEY for anything beyond local smoke tests
docker compose up --build
```

In another terminal, seed demo users (platform owner, tenant owner, etc.):

```bash
docker compose exec api python manage.py bootstrap
```

| URL | Purpose |
|-----|---------|
| http://localhost:5173 | React app (nginx) |
| http://localhost:8000/api/v1/docs/ | OpenAPI / Swagger |
| http://localhost:8000/admin/ | Django admin (after `createsuperuser` if needed) |

Bootstrap logins are documented in `backend/README.md` (e.g. `admin@logimate.com` / `admin123`).

**API-only** (no frontend container): `cd backend && docker compose up --build`.

Ensure `CORS_ALLOWED_ORIGINS` in `backend/.env` includes **http://localhost:5173** if you turned off `DEBUG` or trimmed defaults.

## Repository layout

| Path | Role |
|------|------|
| `backend/` | Django project and apps. |
| `frontend/` | React SPA. |
| `docs/` | Architecture / env / API notes. |

## Phase 12 QA checklist (local)

1. `USE_SQLITE=true python3 -m pytest` (backend)
2. `ruff check .` && `black --check .` (backend)
3. `mypy .` (backend, optional)
4. `npm run lint` && `npm run test` && `npm run build` (frontend)
5. `docker compose config` (repo root) or `docker compose up --build` smoke test

See [docs/PHASE12_SUMMARY.md](docs/PHASE12_SUMMARY.md) for hardening notes and known limitations.
