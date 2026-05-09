import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { seaExportApi } from '@/api/seaExport';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { EmptyState } from '@/pages/settings/SettingsShared';

export function SeaExportDashboardPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('sea_export.read');

  const summary = useQuery({
    queryKey: ['sea-export', 'reports-summary'],
    queryFn: () => seaExportApi.reportsSummary(),
    enabled: canRead,
  });

  if (!canRead) return <EmptyState title="Permission denied" description="No sea export access." />;

  const s = summary.data;

  return (
    <div className="space-y-8">
      <div>
        <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Sea export overview</h2>
        <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          Planning-first exports: bookings, BL stack, containers, load allocation, profitability.
        </p>
      </div>

      {summary.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading summary…</p>}
      {summary.isError && <p className="text-red-500 text-sm">Could not load summary.</p>}

      {s && (
        <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-4">
          {[
            ['Bookings', s.booking_count],
            ['MBLs', s.mbl_count],
            ['HBLs', s.hbl_count],
            ['Containers', s.container_count],
            ['Load plans', s.load_plan_count],
          ].map(([label, val]) => (
            <div
              key={label}
              className={`rounded-xl border px-4 py-5 ${isDark ? 'border-gray-700 bg-gray-950/40' : 'border-gray-200 bg-gray-50'}`}
            >
              <div className={`text-xs uppercase tracking-wide ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>{label}</div>
              <div className={`text-3xl font-semibold mt-1 ${isDark ? 'text-white' : 'text-gray-900'}`}>{val}</div>
            </div>
          ))}
        </div>
      )}

      <div className="flex flex-wrap gap-3">
        <Link
          className={`text-sm font-medium underline-offset-2 hover:underline ${isDark ? 'text-sky-400' : 'text-sky-700'}`}
          to="/app/sea-export/operations/bookings"
        >
          Go to bookings
        </Link>
        <Link
          className={`text-sm font-medium underline-offset-2 hover:underline ${isDark ? 'text-sky-400' : 'text-sky-700'}`}
          to="/app/sea-export/operations/load-plans"
        >
          Load plans
        </Link>
        <Link
          className={`text-sm font-medium underline-offset-2 hover:underline ${isDark ? 'text-sky-400' : 'text-sky-700'}`}
          to="/app/opfinance/profitability"
        >
          Profitability
        </Link>
      </div>
    </div>
  );
}
