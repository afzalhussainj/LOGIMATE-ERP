# Frontend architecture

## Framework choice: Vite + React

- **Vite** was chosen over Next.js for this phase because:
  - The current scope is an **auth-focused SPA** with client-side routing and no server-rendered pages or API routes.
  - **Faster dev experience**: Vite’s ESM-based dev server gives near-instant HMR and quick cold starts.
  - **Simpler deployment**: Build output is static; can be served from any CDN or static host without a Node server.
  - **Existing login UI** was already built with Vite; keeping the same tooling avoids a full migration.
  - **Next.js** would be a better fit later if we add SSR, API routes, or strict SEO requirements.

## Folder structure

```
src/
  api/           # HTTP client and API modules
    client.ts    # Axios instance, request/response interceptors (auth + 401/refresh)
    auth.ts      # Auth endpoints (login, logout, refresh)
  auth/          # Reserved for auth helpers if needed
  components/    # Reusable UI
    logo/        # Logo components
      LogimateLogo.tsx  # Complete LOGO.svg wrapper
      index.ts   # Logo exports
    ui/          # Input, Button, Checkbox, Switch (used by login and dashboard)
  pages/         # Route-level views
    LoginPage.tsx
    OwnerDashboard.tsx
    TenantApp.tsx
  routes/        # Router config and guards
    index.tsx         # createBrowserRouter, RootRedirect
    ProtectedRoute.tsx
    LoginRedirectGuard.tsx
  hooks/         # useAuth, useTheme
  store/         # Zustand auth store (token in memory, user, session)
  utils/         # constants, helpers
  types/         # API contract types (AuthUser, LoginRequest, etc.)
```

## Auth flow

- **Access token**: Stored in memory only (Zustand store). Not in `localStorage` to reduce XSS exposure.
- **Refresh token**: Sent/received via **httpOnly cookie**; backend sets it on login/refresh. Axios is configured with `withCredentials: true`.
- **401 handling**: Response interceptor catches 401, calls `/auth/refresh`, updates in-memory access token, retries the failed request. On refresh failure, session is cleared and user is redirected to `/login`.
- **Logout**: Calls backend logout (to clear refresh cookie), then clears in-memory session and redirects to `/login`.

## Session store (global auth)

The auth store holds:

- `user_id`, `email`, `account_type`, `tenant_id`, `enabled_modules`
- `accessToken` (in memory)
- `isInitialized` (for initial redirect logic)

## Routing and redirects

| Route   | Who can access   | Redirect rules |
|---------|------------------|----------------|
| `/`     | Anyone           | If unauthenticated → `/login`. If OWNER → `/owner`. If TENANT_USER → `/app`. |
| `/login`| Unauthenticated  | If authenticated → `/owner` or `/app` by role. |
| `/owner`| OWNER only       | TENANT_USER → `/app`. Unauthenticated → `/login`. |
| `/app`  | TENANT_USER only | OWNER → `/owner`. Unauthenticated → `/login`. |

- **ProtectedRoute** enforces role: `allowOwnerOnly` blocks TENANT_USER from `/owner`; `allowTenantOnly` blocks OWNER from `/app`.

## Environment

- `VITE_API_BASE_URL`: Base URL for the API (default: `/api`). Set in `.env` or `.env.local`.

## Logo asset

The complete LOGIMATE logo is at `public/svgs/LOGO.svg` and is displayed via the `LogimateLogo` component (`src/components/logo/LogimateLogo.tsx`). The logo is used on:
- Login page (large size)
- Tenant app header (small size)

To update the logo, replace `SVGs/LOGO.svg` at the repo root and copy it to `frontend/public/svgs/LOGO.svg`.
