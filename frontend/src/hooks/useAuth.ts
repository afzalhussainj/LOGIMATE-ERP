import { useAuthStore } from '@/store/authStore';

export function useAuth() {
  const { user, enabledModules, permissions, isInitialized, setSession, clearSession } = useAuthStore();

  const isAuthenticated = Boolean(user);

  const isPlatformOwner = user?.account_type === 'PLATFORM_OWNER';
  const isTenantOwner = user?.account_type === 'TENANT_OWNER';
  const isTenantUser = user?.account_type === 'TENANT_USER';

  return {
    user,
    enabledModules,
    permissions,
    isInitialized,
    isAuthenticated,
    isPlatformOwner,
    isTenantOwner,
    isTenantUser,
    setSession,
    clearSession,
  };
}
