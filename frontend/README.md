# LOGIMATE Frontend

Production-ready React frontend for the multi-tenant SaaS platform (auth UI, route-based redirection, owner dashboard, tenant app placeholder).

## Stack

- **React 18** + **TypeScript**
- **Vite** (see [ARCHITECTURE.md](./ARCHITECTURE.md) for why Vite over Next.js)
- **Tailwind CSS** (dark/light theme)
- **TanStack Query**, **React Hook Form**, **Zod**, **Axios** (interceptors for 401/refresh)
- **Zustand** (auth store), **React Router v6**

## Setup

**From repo root (recommended):** run the setup script to create the Python venv and install frontend deps:

```powershell
.\scripts\setup.ps1
```

**Or manually:**

1. **Node.js** — Install from [nodejs.org](https://nodejs.org) if you don’t have it (includes npm).
2. **Python venv** (optional, for backend/scripts):
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
3. **Frontend:**
   ```bash
   cd frontend
   npm install
   ```
4. **Env** — `frontend\.env` is already created with `VITE_API_BASE_URL=http://localhost:3000/api`. Edit if your API runs elsewhere.
5. **Logo** — The app uses the complete LOGO.svg (`frontend/public/svgs/LOGO.svg`) via the `LogimateLogo` component in `src/components/logo/LogimateLogo.tsx`. To update the logo, replace `SVGs/LOGO.svg` at the repo root and copy it to `frontend/public/svgs/`.

**Run dev server:** `cd frontend && npm run dev`

- **Build:** `npm run build`
- **Preview:** `npm run preview`

## Branch workflow

- Use the **frontend** branch for all frontend development.
- Merge into `main` when features are ready for integration.

## Features

- Login page (pixel-perfect port from `login_page_code_by_AI`), with React Hook Form + Zod and auth API integration.
- Access token in memory; refresh via httpOnly cookie; 401 interceptor with refresh and logout redirect.
- Routes: `/login`, `/owner`, `/app` with role-based redirects and guards.
- Owner dashboard: sidebar (SMEs, Modules, Settings), logged-in owner name, theme toggle, logout.
- Tenant app: tenant name, tenant logo, enabled modules as tiles, logout.
- Dark/light theme support across login and app.
