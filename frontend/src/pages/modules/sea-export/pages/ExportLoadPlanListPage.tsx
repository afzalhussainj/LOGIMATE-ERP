import { Link, useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { seaExportApi } from '@/api/seaExport';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';

export function ExportLoadPlanListPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const [sp] = useSearchParams();
  const mblFilter = sp.get('mbl') ?? '';

  const canRead = isTenantOwner || permissions.includes('sea_export.read');
  const canWrite = isTenantOwner || permissions.includes('sea_export.write');

  const q = useQuery({
    queryKey: ['sea-export', 'load-plans', mblFilter],
    queryFn: () =>
      seaExportApi.listLoadPlans({
        ...(mblFilter ? { mbl: Number(mblFilter) } : {}),
        page_size: 100,
      }),
    enabled: canRead,
  });

  if (!canRead) return <EmptyState title="Permission denied" description="No sea export access." />;

  const rows = q.data?.results ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Load plans</h2>
          <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
            Data-driven allocation grid — structured for future visual stowage without coupling UI to geometry yet.
          </p>
        </div>
        {canWrite && (
          <Link to={mblFilter ? `/app/sea-export/operations/load-plans/new?mbl=${mblFilter}` : '/app/sea-export/operations/load-plans/new'}>
            <Button>New load plan</Button>
          </Link>
        )}
      </div>
      {q.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>}
      {rows.length === 0 && !q.isLoading && <EmptyState title="No load plans" description="Create one from an MBL context." />}
      {rows.length > 0 && (
        <div className={`rounded-xl border overflow-hidden ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <table className="w-full text-sm">
            <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
              <tr>
                <th className="text-left px-4 py-3">Txn</th>
                <th className="text-left px-4 py-3">Sailing</th>
                <th className="text-left px-4 py-3">MBL</th>
                <th className="text-right px-4 py-3">Open</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                  <td className="px-4 py-3 font-mono">{r.transaction_no}</td>
                  <td className="px-4 py-3">{r.sailing_date ?? '—'}</td>
                  <td className="px-4 py-3">{r.mbl ?? '—'}</td>
                  <td className="px-4 py-3 text-right">
                    <Link className="text-sky-500 hover:underline" to={`/app/sea-export/operations/load-plans/${r.id}`}>
                      Allocate
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
