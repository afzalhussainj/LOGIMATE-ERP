import { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { seaExportApi } from '@/api/seaExport';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';

export function ExportHblListPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const [search, setSearch] = useState('');
  const [sp] = useSearchParams();
  const mblFilter = sp.get('mbl') ?? '';

  const canRead = isTenantOwner || permissions.includes('sea_export.read');
  const canWrite = isTenantOwner || permissions.includes('sea_export.write');

  const q = useQuery({
    queryKey: ['sea-export', 'hbls', search, mblFilter],
    queryFn: () =>
      seaExportApi.listHbls({
        search,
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
          <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>House BL</h2>
          <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>One job per HBL for finance allocation.</p>
        </div>
        {canWrite && (
          <Link to={mblFilter ? `/app/sea-export/operations/hbls/new?mbl=${mblFilter}` : '/app/sea-export/operations/hbls/new'}>
            <Button>New HBL</Button>
          </Link>
        )}
      </div>
      <div className="max-w-md">
        <Input placeholder="Search HBL / job" value={search} onChange={(e) => setSearch(e.target.value)} />
      </div>
      {q.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>}
      {!q.isLoading && rows.length === 0 && <EmptyState title="No HBLs" description="Register under an MBL." />}
      {rows.length > 0 && (
        <div className={`rounded-xl border overflow-hidden ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <table className="w-full text-sm">
            <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
              <tr>
                <th className="text-left px-4 py-3">HBL</th>
                <th className="text-left px-4 py-3">MBL</th>
                <th className="text-left px-4 py-3">CBM</th>
                <th className="text-right px-4 py-3">Open</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                  <td className="px-4 py-3 font-mono">{r.hbl_no}</td>
                  <td className="px-4 py-3">{r.mbl_no ?? r.mbl}</td>
                  <td className="px-4 py-3">{r.cbm}</td>
                  <td className="px-4 py-3 text-right">
                    <Link className="text-sky-500 hover:underline" to={`/app/sea-export/operations/hbls/${r.id}`}>
                      View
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
