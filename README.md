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

### Docker

```bash
cd backend
docker compose up --build
```

Ensure `CORS_ALLOWED_ORIGINS` includes your browser origin.

## Repository layout

| Path | Role |
|------|------|
| `backend/` | Django project and apps. |
| `frontend/` | React SPA. |
| `docs/` | Architecture / env / API notes. |

## Phase 12 QA checklist (local)

1. `USE_SQLITE=true python3 -m pytest` (backend)
2. `ruff check .` && `black --check .` (backend)
3. `npm run lint` && `npm run test` && `npm run build` (frontend)
4. `docker compose up` smoke test if using containers
