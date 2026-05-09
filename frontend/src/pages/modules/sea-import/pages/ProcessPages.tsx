import { useTheme } from '@/hooks/useTheme';

export function WorkflowPage() {
  const { isDark } = useTheme();
  return (
    <div>
      <h2 className={`text-2xl font-semibold mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>Workflow</h2>
      <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
        Booking workflow stages are enforced server-side via advance workflow and BL prerequisites.
      </p>
    </div>
  );
}

export function AutomationPage() {
  const { isDark } = useTheme();
  return (
    <div>
      <h2 className={`text-2xl font-semibold mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>Automation</h2>
      <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>Placeholder.</p>
    </div>
  );
}

export function NotificationsPage() {
  const { isDark } = useTheme();
  return (
    <div>
      <h2 className={`text-2xl font-semibold mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>Notifications</h2>
      <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>Placeholder.</p>
    </div>
  );
}
