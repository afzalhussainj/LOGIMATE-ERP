
import { useTheme } from '@/hooks/useTheme';
import { Settings, AlertCircle, CheckCircle, Clock } from 'lucide-react';
import { Button } from '@/components/ui/Button';

export function MaintenanceTab() {
  const { isDark } = useTheme();

  const systemHealth = [
    { name: 'Database', status: 'healthy', lastCheck: '2 hours ago' },
    { name: 'API Gateway', status: 'healthy', lastCheck: 'Just now' },
    { name: 'Cache Service', status: 'healthy', lastCheck: '15 minutes ago' },
    { name: 'Document Storage', status: 'degraded', lastCheck: 'Just now' },
  ];

  return (
    <div>
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
            System Configuration
          </h2>
          <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
            Monitor and manage system health and configuration
          </p>
        </div>
        <Button>
          <Settings className="h-4 w-4 mr-2" />
          Settings
        </Button>
      </div>

      {/* System Health */}
      <div className={`rounded-lg border p-6 mb-8 ${
        isDark ? 'border-gray-700 bg-gray-700/30' : 'border-gray-200 bg-gray-50'
      }`}>
        <h3 className={`text-lg font-semibold mb-4 ${isDark ? 'text-white' : 'text-gray-900'}`}>
          System Health
        </h3>
        <div className="space-y-3">
          {systemHealth.map((item) => (
            <div key={item.name} className="flex items-center justify-between p-3 rounded-lg hover:bg-gray-600/20">
              <div className="flex items-center gap-3">
                {item.status === 'healthy' ? (
                  <CheckCircle className="h-5 w-5 text-green-500" />
                ) : (
                  <AlertCircle className="h-5 w-5 text-yellow-500" />
                )}
                <div>
                  <p className={`font-medium ${isDark ? 'text-white' : 'text-gray-900'}`}>
                    {item.name}
                  </p>
                  <p className={`text-xs ${isDark ? 'text-gray-500' : 'text-gray-500'}`}>
                    Last check: {item.lastCheck}
                  </p>
                </div>
              </div>
              <span className={`text-xs font-semibold px-3 py-1 rounded-full ${
                item.status === 'healthy'
                  ? isDark ? 'bg-green-900/30 text-green-400' : 'bg-green-100 text-green-700'
                  : isDark ? 'bg-yellow-900/30 text-yellow-400' : 'bg-yellow-100 text-yellow-700'
              }`}>
                {item.status}
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* Maintenance Actions */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className={`rounded-lg border p-6 ${
          isDark ? 'border-gray-700 bg-gray-700/30' : 'border-gray-200 bg-gray-50'
        }`}>
          <div className="flex items-center gap-3 mb-4">
            <Clock className={`h-5 w-5 ${isDark ? 'text-blue-400' : 'text-blue-600'}`} />
            <h3 className={`font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
              Scheduled Backups
            </h3>
          </div>
          <p className={`text-sm mb-4 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
            Last backup: Today at 02:00 UTC
          </p>
          <Button variant="secondary" className="w-full">
            Backup Now
          </Button>
        </div>

        <div className={`rounded-lg border p-6 ${
          isDark ? 'border-gray-700 bg-gray-700/30' : 'border-gray-200 bg-gray-50'
        }`}>
          <div className="flex items-center gap-3 mb-4">
            <AlertCircle className={`h-5 w-5 ${isDark ? 'text-orange-400' : 'text-orange-600'}`} />
            <h3 className={`font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
              Data Cleanup
            </h3>
          </div>
          <p className={`text-sm mb-4 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
            Remove old logs and temporary files
          </p>
          <Button variant="secondary" className="w-full">
            Run Cleanup
          </Button>
        </div>
      </div>
    </div>
  );
}
