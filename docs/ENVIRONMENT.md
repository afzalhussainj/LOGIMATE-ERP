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
| `COOKIE_DOMAIN` | Cookie scope (often apex domain in prod). **Leave empty** for local/LAN so cookies match the host you use (`localhost` vs `192.168.x.x`). |
| `COOKIE_SAMESITE` | `Lax` same-site; `None` only with HTTPS + secure cookies. |
| JWT / refresh settings | See `backend/.env.example`. |

### LAN / another device on your Wi‑Fi

Browsers send `Origin: http://YOUR_MAC_IP:5173`. All of the following must match that setup:

1. **`ALLOWED_HOSTS`** — include the Mac’s LAN IP (e.g. `192.168.1.10`) or Django returns **400** and the browser often reports it as a **CORS** failure.
2. **`CORS_ALLOWED_ORIGINS`** — include the **exact** SPA origin, e.g. `http://192.168.1.10:5173` (no trailing slash). Spaces after commas are fine; they are stripped.
3. **`COOKIE_DOMAIN`** — do **not** set `localhost` if you open the app at `http://192.168.x.x:5173`; leave blank so JWT/CSRF cookies work for that host.
4. **Frontend API URL** — the SPA must call the API on the same host the browser can reach, e.g. `VITE_API_BASE_URL=http://192.168.1.10:8000/api/v1` in `frontend/.env` for `npm run dev`, or rebuild the Docker `web` image with that URL baked in.

Restart the Django process after changing `.env`.

## Frontend (`frontend/.env`)

| Variable | Purpose |
|----------|---------|
| `VITE_API_BASE_URL` | Base URL for the API (e.g. `/api` behind a proxy or full URL). |

## Docker

- **Full stack (recommended):** repo root `docker-compose.yml` — `db`, `api` (Django), `web` (nginx + built SPA on **http://localhost:5173**). API on **http://localhost:8000**. Copy `backend/.env.example` → `backend/.env` if you want a custom `SECRET_KEY` or CORS list; otherwise compose sets `DB_*` for PostgreSQL.
- **API only:** `backend/docker-compose.yml` — same `api` + `db` without the frontend container.
- Database host inside containers is **`db`** (compose service name). For the browser, `VITE_API_BASE_URL` in the **web** image is **`http://localhost:8000/api/v1`** so the SPA calls the API on the host-mapped port. Ensure `CORS_ALLOWED_ORIGINS` / `CSRF_TRUSTED_ORIGINS` include **`http://localhost:5173`** (set in `backend/.env` or rely on `DEBUG` extras in `settings.py`).
