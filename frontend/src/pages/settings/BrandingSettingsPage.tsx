import { useEffect, useState } from 'react';
import { Switch } from '@/components/ui/Switch';
import { ToastStack } from '@/components/ui/ToastStack';
import { useTheme } from '@/hooks/useTheme';
import { useToasts } from '@/hooks/useToasts';
import { useTenantSettingsQuery, useUpdateTenantSettingsMutation } from '@/hooks/queries/useTenantAdmin';
import { SettingsCard, SettingsSkeleton } from '@/pages/settings/SettingsShared';

export function BrandingSettingsPage() {
  const { isDark, setTheme } = useTheme();
  const { data, isLoading } = useTenantSettingsQuery();
  const updateMutation = useUpdateTenantSettingsMutation();
  const { toasts, pushToast, dismissToast } = useToasts();

  const [themeDarkMode, setThemeDarkMode] = useState<boolean>(isDark);

  useEffect(() => {
    if (!data) return;
    setThemeDarkMode(Boolean(data.theme_dark_mode));
  }, [data]);

  useEffect(() => {
    const pendingToast = sessionStorage.getItem('theme_save_success_toast');
    if (!pendingToast) return;

    sessionStorage.removeItem('theme_save_success_toast');
    pushToast('success', pendingToast);
  }, [pushToast]);

  const handleThemeToggle = async (checked: boolean) => {
    const previousValue = themeDarkMode;

    setThemeDarkMode(checked);
    setTheme(checked ? 'dark' : 'light');

    try {
      await updateMutation.mutateAsync({ theme_dark_mode: checked });
      sessionStorage.setItem('theme_save_success_toast', 'Theme preference saved successfully.');
      window.location.reload();
    } catch {
      setThemeDarkMode(previousValue);
      setTheme(previousValue ? 'dark' : 'light');
      pushToast('error', 'Failed to save theme preference. Please try again.');
    }
  };

  return (
    <>
      <ToastStack toasts={toasts} onDismiss={dismissToast} />
      <SettingsCard title="Theme & Appearance" subtitle="Customize the appearance of your tenant application.">
        {isLoading ? (
          <SettingsSkeleton />
        ) : (
          <div className="space-y-8">
            <div className="space-y-6">
              <div className="flex items-center justify-between p-4 rounded-lg border border-gray-200 dark:border-gray-700">
                <div>
                  <label className={`text-sm font-medium ${isDark ? 'text-gray-200' : 'text-gray-700'}`}>
                    Dark Mode
                  </label>
                  <p className={`text-xs mt-1 ${isDark ? 'text-gray-400' : 'text-gray-500'}`}>
                    Enable dark theme for a reduced-light viewing experience
                  </p>
                </div>
                <Switch
                  checked={themeDarkMode}
                  onCheckedChange={handleThemeToggle}
                  isDark={isDark}
                />
              </div>
            </div>

            {updateMutation.isPending && (
              <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-500'}`}>
                Saving...
              </p>
            )}
          </div>
        )}
      </SettingsCard>
    </>
  );
}
