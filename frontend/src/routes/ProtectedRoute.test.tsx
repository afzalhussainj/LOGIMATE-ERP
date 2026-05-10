import type { ComponentProps } from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { createMemoryRouter, RouterProvider } from 'react-router-dom';
import { ProtectedRoute } from '@/routes/ProtectedRoute';

vi.mock('@/hooks/useAuth', () => ({
  useAuth: vi.fn(),
}));

import { useAuth } from '@/hooks/useAuth';

const mockUser = (overrides: Partial<NonNullable<ReturnType<typeof useAuth>['user']>> = {}) =>
  ({
    id: 1,
    email: 'a@b.c',
    account_type: 'TENANT_USER',
    ...overrides,
  }) as NonNullable<ReturnType<typeof useAuth>['user']>;

type GuardProps = Pick<ComponentProps<typeof ProtectedRoute>, 'allowOwnerOnly' | 'allowTenantOnly'>;

function renderProtected(initialPath: string, guards: GuardProps = {}) {
  const router = createMemoryRouter(
    [
      { path: '/login', element: <div>Login page</div> },
      { path: '/app', element: <div>App home</div> },
      { path: '/owner', element: <div>Owner home</div> },
      {
        path: '/secret',
        element: (
          <ProtectedRoute {...guards}>
            <div data-testid="protected-child">Secret</div>
          </ProtectedRoute>
        ),
      },
    ],
    { initialEntries: [initialPath] }
  );
  render(<RouterProvider router={router} />);
  return router;
}

describe('ProtectedRoute', () => {
  beforeEach(() => {
    vi.mocked(useAuth).mockReset();
  });

  it('renders nothing until auth is initialized', () => {
    vi.mocked(useAuth).mockReturnValue({
      user: null,
      enabledModules: [],
      permissions: [],
      isInitialized: false,
      isAuthenticated: false,
      isPlatformOwner: false,
      isTenantOwner: false,
      isTenantUser: false,
      setSession: vi.fn(),
      clearSession: vi.fn(),
    });
    renderProtected('/secret', {});
    expect(screen.queryByTestId('protected-child')).toBeNull();
  });

  it('redirects unauthenticated users to login', async () => {
    vi.mocked(useAuth).mockReturnValue({
      user: null,
      enabledModules: [],
      permissions: [],
      isInitialized: true,
      isAuthenticated: false,
      isPlatformOwner: false,
      isTenantOwner: false,
      isTenantUser: false,
      setSession: vi.fn(),
      clearSession: vi.fn(),
    });
    const router = renderProtected('/secret', {});
    await waitFor(() => {
      expect(router.state.location.pathname).toBe('/login');
    });
    expect(screen.queryByTestId('protected-child')).toBeNull();
  });

  it('allows authenticated tenant user to see children', () => {
    vi.mocked(useAuth).mockReturnValue({
      user: mockUser({ account_type: 'TENANT_USER' }),
      enabledModules: [],
      permissions: [],
      isInitialized: true,
      isAuthenticated: true,
      isPlatformOwner: false,
      isTenantOwner: false,
      isTenantUser: true,
      setSession: vi.fn(),
      clearSession: vi.fn(),
    });
    renderProtected('/secret', {});
    expect(screen.getByTestId('protected-child')).toBeInTheDocument();
  });

  it('redirects non–platform owners away from owner-only routes', async () => {
    vi.mocked(useAuth).mockReturnValue({
      user: mockUser({ account_type: 'TENANT_OWNER' }),
      enabledModules: [],
      permissions: [],
      isInitialized: true,
      isAuthenticated: true,
      isPlatformOwner: false,
      isTenantOwner: true,
      isTenantUser: false,
      setSession: vi.fn(),
      clearSession: vi.fn(),
    });
    const router = renderProtected('/secret', { allowOwnerOnly: true });
    await waitFor(() => {
      expect(router.state.location.pathname).toBe('/app');
    });
  });
});
