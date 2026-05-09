import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '@/hooks/useAuth';
import { ROUTES } from '@/utils/constants';

type ProtectedRouteProps = {
  children: React.ReactNode;
  /** Only allow PLATFORM_OWNER. Redirect others to /app. */
  allowOwnerOnly?: boolean;
  /** Only allow TENANT_OWNER or TENANT_USER. Redirect PLATFORM_OWNER to /owner. */
  allowTenantOnly?: boolean;
};

export function ProtectedRoute({
  children,
  allowOwnerOnly,
  allowTenantOnly,
}: ProtectedRouteProps) {
  const location = useLocation();
  const { isAuthenticated, isPlatformOwner, isInitialized } = useAuth();

  // Show nothing while checking session
  if (!isInitialized) {
    return null;
  }

  if (!isAuthenticated) {
    return <Navigate to={ROUTES.LOGIN} state={{ from: location }} replace />;
  }

  if (allowOwnerOnly && !isPlatformOwner) {
    return <Navigate to={ROUTES.APP} replace />;
  }

  if (allowTenantOnly && isPlatformOwner) {
    return <Navigate to={ROUTES.OWNER} replace />;
  }

  return <>{children}</>;
}
