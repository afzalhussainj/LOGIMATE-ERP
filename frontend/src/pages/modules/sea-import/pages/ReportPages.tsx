import { useQuery } from '@tanstack/react-query';
import { seaImportApi } from '@/api/seaImport';
import { ReportHubLinks } from '@/components/reporting/ReportHubLinks';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { EmptyState } from '@/pages/settings/SettingsShared';

export function SeaImportSummaryReportPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('sea_import.read');

  const q = useQuery({
    queryKey: ['sea-import', 'reports-summary'],
    queryFn: () => seaImportApi.reportsSummary(),
    enabled: canRead,
  });

  if (!canRead) return <EmptyState title="Permission denied" description="No sea import access." />;

  const s = q.data;

  return (
    <div className="space-y-6">
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Operations summary</h2>
      {q.isLoading && <p className="text-sm opacity-70">Loading…</p>}
      {q.isError && <p className="text-sm text-red-500">Could not load summary.</p>}
      {!q.isLoading && !q.isError && !s && <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>No data.</p>}
      {s && (
        <pre className={`text-xs overflow-auto p-4 rounded-lg border ${isDark ? 'border-gray-700 bg-gray-950/50' : 'border-gray-200 bg-gray-50'}`}>
          {JSON.stringify(s, null, 2)}
        </pre>
      )}
    </div>
  );
}

export function CostAnalysisPage() {
  return (
    <ReportHubLinks
      heading="Cost analysis"
      description="Sea freight costing ties into shared financial reports once voyage and booking costs are fully mapped."
    />
  );
}

export function PerformanceMetricsPage() {
  return (
    <ReportHubLinks
      heading="Performance"
      description="Use operational reports and the dashboard for bookings, containers, and cycle-time style KPIs."
    />
  );
}
