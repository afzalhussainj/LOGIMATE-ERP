import { useTheme } from '@/hooks/useTheme';

export function SystemConfigPage() {
  const { isDark } = useTheme();
  return (
    <div>
      <h2 className={`text-2xl font-semibold mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>System configuration</h2>
      <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>Sea import maintenance placeholders mirror other modules.</p>
    </div>
  );
}

export function AuditLogsPage() {
  const { isDark } = useTheme();
  return (
    <div>
      <h2 className={`text-2xl font-semibold mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>Audit logs</h2>
      <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>Coming soon.</p>
    </div>
  );
}

export function DataSyncPage() {
  const { isDark } = useTheme();
  return (
    <div>
      <h2 className={`text-2xl font-semibold mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>Data sync</h2>
      <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>Coming soon.</p>
    </div>
  );
}
