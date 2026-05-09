
import { useTheme } from '@/hooks/useTheme';
import { Settings, Lock, Bell, Database } from 'lucide-react';
import { Button } from '@/components/ui/Button';

export function SettingsPage() {
  const { isDark } = useTheme();

  const settings = [
    {
      id: 'company',
      icon: Settings,
      title: 'Company Settings',
      description: 'Update company information and branding',
    },
    {
      id: 'security',
      icon: Lock,
      title: 'Security',
      description: 'Manage authentication and security policies',
    },
    {
      id: 'notifications',
      icon: Bell,
      title: 'Notifications',
      description: 'Configure notification preferences',
    },
    {
      id: 'database',
      icon: Database,
      title: 'Data Management',
      description: 'Export, backup, and manage data',
    },
  ];

  return (
    <div>
      <div className="mb-8">
        <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
          Settings
        </h2>
        <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          Manage your organization settings and preferences
        </p>
      </div>

      {/* Settings Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {settings.map((setting) => {
          const Icon = setting.icon;
          return (
            <div
              key={setting.id}
              className={`rounded-lg border p-6 ${
                isDark ? 'border-gray-700 bg-gray-700/30' : 'border-gray-200 bg-white'
              }`}
            >
              <div className="flex items-start justify-between mb-4">
                <div className="flex items-center gap-3">
                  <div className={`p-2 rounded-lg ${
                    isDark ? 'bg-blue-900/30' : 'bg-blue-50'
                  }`}>
                    <Icon className={`h-5 w-5 ${
                      isDark ? 'text-blue-400' : 'text-blue-600'
                    }`} />
                  </div>
                  <div>
                    <h3 className={`font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
                      {setting.title}
                    </h3>
                    <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
                      {setting.description}
                    </p>
                  </div>
                </div>
              </div>
              <Button variant="secondary" className="w-full">
                Configure
              </Button>
            </div>
          );
        })}
      </div>
    </div>
  );
}
