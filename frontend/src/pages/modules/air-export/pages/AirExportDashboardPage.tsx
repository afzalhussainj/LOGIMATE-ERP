import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { airExportApi } from '@/api/airExport';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { EmptyState } from '@/pages/settings/SettingsShared';

export function AirExportDashboardPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('air_export.read');

  const mawbs = useQuery({
    queryKey: ['air-export', 'mawbs', 'count'],
    queryFn: () => airExportApi.listMawbs({ page_size: 1 }),
    enabled: canRead,
  });
  const hawbs = useQuery({
    queryKey: ['air-export', 'hawbs', 'count'],
    queryFn: () => airExportApi.listHawbs({ page_size: 1 }),
    enabled: canRead,
  });

  if (!canRead) {
    return <EmptyState title="Permission denied" description="You need air_export.read to view this module." />;
  }

  const mc = mawbs.data?.count ?? '—';
  const hc = hawbs.data?.count ?? '—';

  return (
    <div className="space-y-8">
      <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
        Create an <strong>Air Export</strong> job in Operations Foundation first, then register MAWB against that job and add HAWBs
        under the MAWB.
      </p>
      <div className="grid sm:grid-cols-2 gap-6">
        <div className={`rounded-xl border p-6 ${isDark ? 'border-gray-700 bg-gray-900/40' : 'border-gray-200'}`}>
          <div className={`text-sm uppercase tracking-wide ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>Open MAWBs</div>
          <div className={`text-3xl font-semibold mt-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>{mc}</div>
          <Link to="/app/air-export/operations/mawbs" className="text-emerald-500 text-sm mt-3 inline-block hover:underline">
            Manage MAWBs →
          </Link>
        </div>
        <div className={`rounded-xl border p-6 ${isDark ? 'border-gray-700 bg-gray-900/40' : 'border-gray-200'}`}>
          <div className={`text-sm uppercase tracking-wide ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>House bills</div>
          <div className={`text-3xl font-semibold mt-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>{hc}</div>
          <Link to="/app/air-export/operations/hawbs" className="text-emerald-500 text-sm mt-3 inline-block hover:underline">
            Manage HAWBs →
          </Link>
        </div>
      </div>
      <div className="flex flex-wrap gap-3">
        <Link
          to="/app/foundation/jobs/new"
          className={`inline-flex items-center px-4 py-2 rounded-lg text-sm font-medium border ${
            isDark ? 'border-gray-600 hover:bg-gray-800' : 'border-gray-300 hover:bg-gray-50'
          }`}
        >
          New export job
        </Link>
        <Link
          to="/app/air-export/reports/commission"
          className={`inline-flex items-center px-4 py-2 rounded-lg text-sm font-medium border ${
            isDark ? 'border-gray-600 hover:bg-gray-800' : 'border-gray-300 hover:bg-gray-50'
          }`}
        >
          Commission preview
        </Link>
      </div>
    </div>
  );
}
