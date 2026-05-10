# Environment variables

## Backend (`backend/.env` or Docker env)

| Variable | Purpose |
|----------|---------|
| `DEBUG` | Django debug (never `True` in production). |
| `SECRET_KEY` | Django secret; **must** be unique per deployment. |
| `ALLOWED_HOSTS` | Comma-separated hostnames. |
| `DATABASE_URL` / `DB_*` | PostgreSQL connection (see `backend/.env.example`). |
| `USE_SQLITE` | When `true`, uses SQLite for **local tests** / lightweight runs (not production). |
| `CORS_ALLOWED_ORIGINS` | Comma-separated frontend origins (include Vite dev server, e.g. `http://127.0.0.1:5173`). |
| `CORS_ALLOW_CREDENTIALS` | Must be `True` when using cookie-based auth. |
| `SECURE_COOKIES` | `True` with HTTPS in production. |
| `COOKIE_DOMAIN` | Cookie scope (often apex domain in prod). |
| `COOKIE_SAMESITE` | `Lax` same-site; `None` only with HTTPS + secure cookies. |
| JWT / refresh settings | See `backend/.env.example`. |

## Frontend (`frontend/.env`)

| Variable | Purpose |
|----------|---------|
| `VITE_API_BASE_URL` | Base URL for the API (e.g. `/api` behind a proxy or full URL). |

## Docker

Compose files live under `backend/`; database host `db` matches the compose service name. Local browser → frontend on **5173** (Vite default) → ensure CORS lists that origin.
