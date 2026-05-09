import React, { useEffect } from 'react';
import { createRoot } from 'react-dom/client';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { tenantApi } from '@/api/tenant';
import { useAuthStore } from '@/store/authStore';
import { authApi } from '@/api/auth';
import { AppRoutes } from '@/routes';
import { STORAGE_KEYS } from '@/utils/constants';
import '@/index.css';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: 1, refetchOnWindowFocus: false },
  },
});

function applyThemePreference(isDarkMode: boolean) {
  if (isDarkMode) {
    document.documentElement.classList.add('dark');
    localStorage.setItem(STORAGE_KEYS.THEME, 'dark');
  } else {
    document.documentElement.classList.remove('dark');
    localStorage.setItem(STORAGE_KEYS.THEME, 'light');
  }
}

function App() {
  useEffect(() => {
    const initSession = async () => {
      try {
        // Step 1: Try to get user session directly (GET doesn't need CSRF)
        const data = await authApi.getMe();
        useAuthStore.getState().setSession(data.user, data.enabled_modules, data.permissions);

        if (typeof data.theme_dark_mode === 'boolean') {
          applyThemePreference(data.theme_dark_mode);
        } else {
          // Fallback while backend session payload is being rolled out.
          try {
            const settings = await tenantApi.getSettings();
            applyThemePreference(Boolean(settings.theme_dark_mode));
          } catch {
            console.info('Could not load theme preference');
          }
        }
      } catch (error: any) {
        // Step 3: If 401, try to refresh the token
        if (error.response?.status === 401) {
          try {
            await authApi.refresh();
            // If refresh succeeds, try getMe again
            const data = await authApi.getMe();
            useAuthStore.getState().setSession(data.user, data.enabled_modules, data.permissions);

            if (typeof data.theme_dark_mode === 'boolean') {
              applyThemePreference(data.theme_dark_mode);
            } else {
              try {
                const settings = await tenantApi.getSettings();
                applyThemePreference(Boolean(settings.theme_dark_mode));
              } catch {
                console.info('Could not load theme preference');
              }
            }
          } catch (refreshError) {
            // Refresh failed, user needs to login
            console.info('Session expired, please login');
          }
        }
      } finally {
        useAuthStore.getState().setInitialized(true);
      }
    };

    initSession();
  }, []);

  return (
    <QueryClientProvider client={queryClient}>
      <AppRoutes />
    </QueryClientProvider>
  );
}

createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
