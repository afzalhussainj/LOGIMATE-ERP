
import { useTheme } from '@/hooks/useTheme';
import { MaintenanceTab } from '@/pages/modules/air-export/tabs/MaintenanceTab';

export function SystemConfigPage() {
  return <MaintenanceTab />;
}

export function AuditLogsPage() {
  const { isDark } = useTheme();
  
  return (
    <div>
      <h2 className={`text-2xl font-semibold mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>
        Audit Logs
      </h2>
      <p className={`text-sm mb-6 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
        Complete history of system changes and user actions
      </p>
      <div className={`rounded-lg border p-8 ${
        isDark ? 'border-gray-700 bg-gray-700/30' : 'border-gray-200 bg-gray-50'
      }`}>
        <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>
          Audit logs viewer coming soon
        </p>
      </div>
    </div>
  );
}

export function DataSyncPage() {
  const { isDark } = useTheme();
  
  return (
    <div>
      <h2 className={`text-2xl font-semibold mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>
        Data Synchronization
      </h2>
      <p className={`text-sm mb-6 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
        Sync data with external systems and databases
      </p>
      <div className={`rounded-lg border p-8 ${
        isDark ? 'border-gray-700 bg-gray-700/30' : 'border-gray-200 bg-gray-50'
      }`}>
        <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>
          Data sync dashboard coming soon
        </p>
      </div>
    </div>
  );
}
