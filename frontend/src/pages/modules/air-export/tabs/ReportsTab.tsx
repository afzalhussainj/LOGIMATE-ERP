
import { useTheme } from '@/hooks/useTheme';
import { BarChart3, TrendingUp, DollarSign, Package } from 'lucide-react';

export function ReportsTab() {
  const { isDark } = useTheme();

  const stats = [
    {
      label: 'Total Shipments',
      value: '1,284',
      icon: Package,
      change: '+12.5%',
      positive: true,
    },
    {
      label: 'Total Value',
      value: '$2.4M',
      icon: DollarSign,
      change: '+8.2%',
      positive: true,
    },
    {
      label: 'Avg Cost/Unit',
      value: '$1,870',
      icon: TrendingUp,
      change: '-3.1%',
      positive: true,
    },
    {
      label: 'Processing Time',
      value: '4.2 days',
      icon: BarChart3,
      change: '-15%',
      positive: true,
    },
  ];

  return (
    <div>
      <div className="mb-8">
        <h2 className={`text-2xl font-semibold mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>
          Shipment Analytics
        </h2>
        <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          Key metrics and performance insights for your air import operations
        </p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        {stats.map((stat) => {
          const Icon = stat.icon;
          return (
            <div
              key={stat.label}
              className={`rounded-lg p-6 ${
                isDark ? 'bg-gray-700/50' : 'bg-white'
              } border ${isDark ? 'border-gray-600' : 'border-gray-200'}`}
            >
              <div className="flex items-center justify-between mb-4">
                <Icon className={`h-5 w-5 ${isDark ? 'text-blue-400' : 'text-blue-600'}`} />
                <span className={`text-xs font-semibold ${
                  stat.positive ? isDark ? 'text-green-400' : 'text-green-600' : isDark ? 'text-red-400' : 'text-red-600'
                }`}>
                  {stat.change}
                </span>
              </div>
              <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
                {stat.label}
              </p>
              <p className={`text-2xl font-bold mt-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>
                {stat.value}
              </p>
            </div>
          );
        })}
      </div>

      {/* Charts Placeholder */}
      <div className={`rounded-lg border p-8 ${
        isDark ? 'border-gray-700 bg-gray-700/30' : 'border-gray-200 bg-gray-50'
      }`}>
        <div className="h-64 flex items-center justify-center">
          <div className="text-center">
            <BarChart3 className={`h-12 w-12 mx-auto mb-3 ${
              isDark ? 'text-gray-500' : 'text-gray-400'
            }`} />
            <p className={`font-medium ${isDark ? 'text-gray-300' : 'text-gray-700'}`}>
              Chart visualization will appear here
            </p>
            <p className={`text-sm ${isDark ? 'text-gray-500' : 'text-gray-500'}`}>
              Integration with charting library pending
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
