import { Link, useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { seaImportApi } from '@/api/seaImport';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';

export function ImportMblDetailPage() {
  const { id } = useParams();
  const pk = id ? Number(id) : NaN;
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('sea_import.read');

  const mbl = useQuery({
    queryKey: ['sea-import', 'mbl', pk],
    queryFn: () => seaImportApi.getMbl(pk),
    enabled: canRead && Number.isFinite(pk),
  });

  const hbls = useQuery({
    queryKey: ['sea-import', 'hbls', 'mbl', pk],
    queryFn: () => seaImportApi.listHbls({ mbl: pk, page_size: 100 }),
    enabled: canRead && Number.isFinite(pk),
  });

  if (!canRead) return <EmptyState title="Permission denied" description="No sea import access." />;
  if (!Number.isFinite(pk)) return <EmptyState title="Invalid MBL" description="Check the URL and try again." />;

  if (mbl.isLoading) return <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>;
  if (mbl.isError || !mbl.data) return <p className="text-red-500 text-sm">MBL not found.</p>;

  const r = mbl.data;

  return (
    <div className="space-y-6">
      <div>
        <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>{r.mbl_no}</h2>
        <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          Booking {r.booking} · Job {r.job_id ?? '—'}
        </p>
      </div>
      <div className="flex flex-wrap gap-3 text-sm">
        <Link className="text-sky-600 hover:underline dark:text-sky-400" to={`/app/sea-import/operations/hbls?mbl=${pk}`}>
          House bills under this MBL
        </Link>
        <Link className="text-sky-600 hover:underline dark:text-sky-400" to={`/app/sea-import/operations/mbls/${pk}/edit`}>
          Edit MBL
        </Link>
      </div>
      <div>
        <h3 className={`font-semibold mb-2 ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>HBLs</h3>
        {(hbls.data?.results ?? []).length === 0 && <p className={`text-sm ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>None yet.</p>}
        <ul className="space-y-1">
          {(hbls.data?.results ?? []).map((h) => (
            <li key={h.id}>
              <Link className="text-sky-500 hover:underline font-mono text-sm" to={`/app/sea-import/operations/hbls/${h.id}`}>
                {h.hbl_no}
              </Link>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
