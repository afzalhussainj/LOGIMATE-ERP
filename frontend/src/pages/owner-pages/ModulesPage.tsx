import { useTheme } from '@/hooks/useTheme';
import { Plus, Power } from 'lucide-react';
import { Button } from '@/components/ui/Button';

export function ModulesPage() {
  const { isDark } = useTheme();

  const modules = [
    {
      id: 'air-import',
      name: 'Air Import',
      description: 'International air freight management',
      status: 'published',
      users: 45,
    },
    {
      id: 'ocean-freight',
      name: 'Ocean Freight',
      description: 'Maritime shipping and logistics',
      status: 'beta',
      users: 12,
    },
    {
      id: 'customs-broker',
      name: 'Customs Broker',
      description: 'Customs documentation and clearance',
      status: 'coming-soon',
      users: 0,
    },
  ];

  return (
    <div>
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
            Modules
          </h2>
          <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
            Configure and manage available modules
          </p>
        </div>
        <Button>
          <Plus className="h-4 w-4 mr-2" />
          Add Module
        </Button>
      </div>

      {/* Modules Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {modules.map((module) => (
          <div
            key={module.id}
            className={`rounded-lg border p-6 ${
              isDark ? 'border-gray-700 bg-gray-700/30' : 'border-gray-200 bg-white'
            }`}
          >
            <div className="flex items-start justify-between mb-4">
              <div>
                <h3 className={`text-lg font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
                  {module.name}
                </h3>
                <p className={`text-xs mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
                  {module.description}
                </p>
              </div>
              <Power className={`h-5 w-5 ${
                module.status === 'published'
                  ? isDark
                    ? 'text-green-400'
                    : 'text-green-600'
                  : isDark
                    ? 'text-gray-500'
                    : 'text-gray-400'
              }`} />
            </div>

            <div className="pt-4 border-t border-gray-700/30 dark:border-gray-600/30 flex items-center justify-between">
              <span className={`text-xs ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
                {module.users} users
              </span>
              <span className={`text-xs font-semibold px-2 py-1 rounded ${
                module.status === 'published'
                  ? isDark
                    ? 'bg-green-900/30 text-green-400'
                    : 'bg-green-100 text-green-700'
                  : module.status === 'beta'
                    ? isDark
                      ? 'bg-blue-900/30 text-blue-400'
                      : 'bg-blue-100 text-blue-700'
                    : isDark
                      ? 'bg-gray-700 text-gray-400'
                      : 'bg-gray-200 text-gray-700'
              }`}>
                {module.status}
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
