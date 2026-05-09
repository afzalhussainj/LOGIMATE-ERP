import { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { seaExportApi } from '@/api/seaExport';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';

export function ExportContainerListPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const [search, setSearch] = useState('');
  const [sp] = useSearchParams();
  const hblFilter = sp.get('hbl') ?? '';
  const jobFilter = sp.get('job') ?? '';

  const canRead = isTenantOwner || permissions.includes('sea_export.read');
  const canWrite = isTenantOwner || permissions.includes('sea_export.write');

  const q = useQuery({
    queryKey: ['sea-export', 'containers', search, hblFilter, jobFilter],
    queryFn: () =>
      seaExportApi.listContainers({
        search,
        ...(hblFilter ? { hbl: Number(hblFilter) } : {}),
        ...(jobFilter ? { job: Number(jobFilter) } : {}),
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
          <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Containers</h2>
          <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>Linked to HBL; lifecycle parallel to booking milestones.</p>
        </div>
        {canWrite && (
          <Link to={hblFilter ? `/app/sea-export/operations/containers/new?hbl=${hblFilter}` : '/app/sea-export/operations/containers/new'}>
            <Button>New container</Button>
          </Link>
        )}
      </div>
      <div className="max-w-md">
        <Input placeholder="Search container / seal" value={search} onChange={(e) => setSearch(e.target.value)} />
      </div>
      {q.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>}
      {!q.isLoading && rows.length === 0 && <EmptyState title="No containers" description="Create under an HBL." />}
      {rows.length > 0 && (
        <div className={`rounded-xl border overflow-hidden ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <table className="w-full text-sm">
            <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
              <tr>
                <th className="text-left px-4 py-3">Container</th>
                <th className="text-left px-4 py-3">HBL</th>
                <th className="text-left px-4 py-3">Status</th>
                <th className="text-right px-4 py-3">Open</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                  <td className="px-4 py-3 font-mono">{r.container_no}</td>
                  <td className="px-4 py-3">{r.hbl_no ?? r.hbl}</td>
                  <td className="px-4 py-3">{r.status}</td>
                  <td className="px-4 py-3 text-right">
                    <Link className="text-sky-500 hover:underline" to={`/app/sea-export/operations/containers/${r.id}`}>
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
