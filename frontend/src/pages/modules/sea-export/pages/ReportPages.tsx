import { useQuery } from '@tanstack/react-query';
import { seaExportApi } from '@/api/seaExport';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { EmptyState } from '@/pages/settings/SettingsShared';

export function SeaExportSummaryReportPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('sea_export.read');

  const q = useQuery({
    queryKey: ['sea-export', 'reports-summary'],
    queryFn: () => seaExportApi.reportsSummary(),
    enabled: canRead,
  });

  if (!canRead) return <EmptyState title="Permission denied" description="No sea export access." />;

  const s = q.data;

  return (
    <div className="space-y-6">
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Operations summary</h2>
      {q.isLoading && <p className="text-sm opacity-70">Loading…</p>}
      {s && (
        <pre className={`text-xs overflow-auto p-4 rounded-lg border ${isDark ? 'border-gray-700 bg-gray-950/50' : 'border-gray-200 bg-gray-50'}`}>
          {JSON.stringify(s, null, 2)}
        </pre>
      )}
    </div>
  );
}

export function SeaExportCostAnalysisPage() {
  const { isDark } = useTheme();
  return (
    <div>
      <h2 className={`text-2xl font-semibold mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>Cost analysis</h2>
      <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
        Placeholder — tie booking / HBL costs when BI dashboards land.
      </p>
    </div>
  );
}

export function SeaExportPerformanceMetricsPage() {
  const { isDark } = useTheme();
  return (
    <div>
      <h2 className={`text-2xl font-semibold mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>Performance</h2>
      <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>Placeholder.</p>
    </div>
  );
}
