
import { useTheme } from '@/hooks/useTheme';
import { ProcessTab } from '@/pages/modules/air-export/tabs/ProcessTab';

export function WorkflowPage() {
  return <ProcessTab />;
}

export function AutomationPage() {
  const { isDark } = useTheme();
  
  return (
    <div>
      <h2 className={`text-2xl font-semibold mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>
        Automation Rules
      </h2>
      <p className={`text-sm mb-6 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
        Configure automated actions and triggers
      </p>
      <div className={`rounded-lg border p-8 ${
        isDark ? 'border-gray-700 bg-gray-700/30' : 'border-gray-200 bg-gray-50'
      }`}>
        <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>
          Automation rules editor coming soon
        </p>
      </div>
    </div>
  );
}

export function NotificationsPage() {
  const { isDark } = useTheme();
  
  return (
    <div>
      <h2 className={`text-2xl font-semibold mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>
        Notifications
      </h2>
      <p className={`text-sm mb-6 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
        Manage notification settings and preferences
      </p>
      <div className={`rounded-lg border p-8 ${
        isDark ? 'border-gray-700 bg-gray-700/30' : 'border-gray-200 bg-gray-50'
      }`}>
        <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>
          Notification management console coming soon
        </p>
      </div>
    </div>
  );
}
