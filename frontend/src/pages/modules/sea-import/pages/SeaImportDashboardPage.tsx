import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { seaImportApi } from '@/api/seaImport';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { EmptyState } from '@/pages/settings/SettingsShared';

export function SeaImportDashboardPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('sea_import.read');

  const summary = useQuery({
    queryKey: ['sea-import', 'reports-summary'],
    queryFn: () => seaImportApi.reportsSummary(),
    enabled: canRead,
  });

  if (!canRead) return <EmptyState title="Permission denied" description="No sea import access." />;

  const s = summary.data;

  return (
    <div className="space-y-8">
      <div>
        <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Sea import overview</h2>
        <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          Booking‑centric imports with strict BL hierarchy and container tracking.
        </p>
      </div>

      {summary.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading summary…</p>}
      {summary.isError && <p className="text-red-500 text-sm">Could not load summary.</p>}

      {s && (
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            ['Bookings', s.booking_count],
            ['MBLs', s.mbl_count],
            ['HBLs', s.hbl_count],
            ['Containers', s.container_count],
            ['Draft delivery orders', s.open_delivery_orders],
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
          to="/app/sea-import/operations/bookings"
        >
          Go to bookings
        </Link>
        <Link
          className={`text-sm font-medium underline-offset-2 hover:underline ${isDark ? 'text-sky-400' : 'text-sky-700'}`}
          to="/app/sea-import/operations/containers"
        >
          Track containers
        </Link>
        <Link
          className={`text-sm font-medium underline-offset-2 hover:underline ${isDark ? 'text-sky-400' : 'text-sky-700'}`}
          to="/app/sea-import/operations/demurrage"
        >
          Demurrage calculator
        </Link>
      </div>
    </div>
  );
}
