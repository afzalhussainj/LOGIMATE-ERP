import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { airImportApi } from '@/api/airImport';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { EmptyState } from '@/pages/settings/SettingsShared';

export function AirImportDashboardPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('air_import.read');

  const mawbs = useQuery({
    queryKey: ['air-import', 'mawbs', 'count'],
    queryFn: () => airImportApi.listMawbs({ page_size: 1 }),
    enabled: canRead,
  });
  const hawbs = useQuery({
    queryKey: ['air-import', 'hawbs', 'count'],
    queryFn: () => airImportApi.listHawbs({ page_size: 1 }),
    enabled: canRead,
  });

  if (!canRead) {
    return <EmptyState title="Permission denied" description="You need air import read access." />;
  }

  return (
    <div className="space-y-8">
      <div>
        <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Air Import overview</h2>
        <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          Register master and house airway bills; each HAWB gets its own job for costs and billing.
        </p>
      </div>

      <div className="grid sm:grid-cols-2 gap-4">
        <div className={`rounded-xl border p-6 ${isDark ? 'border-gray-800 bg-gray-900/40' : 'border-gray-200 bg-white'}`}>
          <div className="text-sm opacity-70">MAWBs</div>
          <div className="text-3xl font-mono mt-1">{mawbs.data?.count ?? '—'}</div>
          <Link to="/app/air-import/operations/mawbs" className="text-indigo-500 text-sm mt-3 inline-block hover:underline">
            View MAWBs
          </Link>
        </div>
        <div className={`rounded-xl border p-6 ${isDark ? 'border-gray-800 bg-gray-900/40' : 'border-gray-200 bg-white'}`}>
          <div className="text-sm opacity-70">HAWBs</div>
          <div className="text-3xl font-mono mt-1">{hawbs.data?.count ?? '—'}</div>
          <Link to="/app/air-import/operations/hawbs" className="text-indigo-500 text-sm mt-3 inline-block hover:underline">
            View HAWBs
          </Link>
        </div>
      </div>

      {(mawbs.isError || hawbs.isError) && <p className="text-red-500 text-sm">Failed to load summary.</p>}
    </div>
  );
}
