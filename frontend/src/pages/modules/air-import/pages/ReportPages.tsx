
import { useTheme } from '@/hooks/useTheme';
import { ReportsTab } from '@/pages/modules/air-import/tabs/ReportsTab';

export function ShipmentAnalyticsPage() {
  return <ReportsTab />;
}

export function CostAnalysisPage() {
  const { isDark } = useTheme();
  
  return (
    <div>
      <h2 className={`text-2xl font-semibold mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>
        Cost Analysis
      </h2>
      <p className={`text-sm mb-6 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
        Detailed cost breakdown and optimization insights
      </p>
      <div className={`rounded-lg border p-8 ${
        isDark ? 'border-gray-700 bg-gray-700/30' : 'border-gray-200 bg-gray-50'
      }`}>
        <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>
          Cost analysis dashboard coming soon
        </p>
      </div>
    </div>
  );
}

export function PerformanceMetricsPage() {
  const { isDark } = useTheme();
  
  return (
    <div>
      <h2 className={`text-2xl font-semibold mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>
        Performance Metrics
      </h2>
      <p className={`text-sm mb-6 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
        Key performance indicators and trend analysis
      </p>
      <div className={`rounded-lg border p-8 ${
        isDark ? 'border-gray-700 bg-gray-700/30' : 'border-gray-200 bg-gray-50'
      }`}>
        <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>
          Performance metrics dashboard coming soon
        </p>
      </div>
    </div>
  );
}
