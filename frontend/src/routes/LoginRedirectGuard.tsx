import { Navigate } from 'react-router-dom';
import { useAuth } from '@/hooks/useAuth';
import { ROUTES } from '@/utils/constants';

/**
 * Wraps the login page: if user is already authenticated, redirect to the correct dashboard.
 */
export function LoginRedirectGuard({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isPlatformOwner, isInitialized } = useAuth();

  // Wait for session check to complete
  if (!isInitialized) {
    return null;
  }

  if (isAuthenticated) {
    return <Navigate to={isPlatformOwner ? ROUTES.OWNER : ROUTES.APP} replace />;
  }

  return <>{children}</>;
}
