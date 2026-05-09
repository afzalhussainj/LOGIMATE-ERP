import type { ReactNode } from 'react';
import { Link, Navigate, useLocation } from 'react-router-dom';
import { ShieldX } from 'lucide-react';
import { useAuth } from '@/hooks/useAuth';
import { ROUTES } from '@/utils/constants';
import { useTheme } from '@/hooks/useTheme';

interface TenantOwnerOnlyRouteProps {
  children: ReactNode;
}

export function TenantOwnerOnlyRoute({ children }: TenantOwnerOnlyRouteProps) {
  const location = useLocation();
  const { isAuthenticated, isInitialized, user } = useAuth();
  const { isDark } = useTheme();

  if (!isInitialized) return null;

  if (!isAuthenticated) {
    return <Navigate to={ROUTES.LOGIN} state={{ from: location }} replace />;
  }

  if (user?.account_type !== 'TENANT_OWNER') {
    return (
      <div className="min-h-[60vh] flex items-center justify-center">
        <div
          className={`max-w-lg w-full rounded-2xl border p-8 text-center ${
            isDark ? 'bg-gray-950 border-gray-800 text-gray-200' : 'bg-white border-gray-200 text-gray-800'
          }`}
        >
          <ShieldX className="h-10 w-10 mx-auto text-red-400 mb-4" />
          <h1 className="font-serif text-3xl">403 - Access denied</h1>
          <p className="mt-3 text-sm opacity-80">
            Settings are available only to Tenant Owners.
          </p>
          <Link
            to={ROUTES.APP}
            className={`inline-flex mt-5 rounded-lg px-4 py-2 text-sm font-semibold ${
              isDark ? 'bg-indigo-500/20 text-indigo-200' : 'bg-indigo-100 text-indigo-700'
            }`}
          >
            Back to App
          </Link>
        </div>
      </div>
    );
  }

  return <>{children}</>;
}
