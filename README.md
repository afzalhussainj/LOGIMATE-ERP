# LOGIMATE

FYP PROJECT

## Getting started

- **Python venv:** `python -m venv venv` then `.\venv\Scripts\Activate.ps1` (Windows).
- **One-time setup:** run `.\scripts\setup.ps1` from the repo root (creates venv, runs `npm install` in `frontend` if Node/npm is installed).
- **Env:** Root `.env` and `frontend\.env` are present; edit `frontend\.env` to set `VITE_API_BASE_URL` for the API.
- **Frontend:** Install [Node.js](https://nodejs.org) if needed, then `cd frontend && npm install && npm run dev`.

## Repository structure

| Directory   | Branch    | Purpose                                      |
|------------|-----------|----------------------------------------------|
| `frontend/`| `frontend`| Frontend code — frontend developers work here |
| `backend/` | `backend` | Backend code — backend developers work here  |

- **main** — integration branch; merge from `frontend` and `backend` when ready.
- **frontend** — branch for frontend development.
- **backend** — branch for backend development.
