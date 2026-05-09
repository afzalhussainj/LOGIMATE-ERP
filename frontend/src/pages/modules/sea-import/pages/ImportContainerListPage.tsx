import { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { seaImportApi } from '@/api/seaImport';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';

export function ImportContainerListPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const [searchParams] = useSearchParams();
  const hblFilter = searchParams.get('hbl') ?? '';
  const jobFilter = searchParams.get('job') ?? '';
  const [search, setSearch] = useState('');
  const canRead = isTenantOwner || permissions.includes('sea_import.read');
  const canWrite = isTenantOwner || permissions.includes('sea_import.write');

  const q = useQuery({
    queryKey: ['sea-import', 'containers', search, hblFilter, jobFilter],
    queryFn: () =>
      seaImportApi.listContainers({
        search,
        hbl: hblFilter || undefined,
        job: jobFilter || undefined,
        page_size: 100,
      }),
    enabled: canRead,
  });

  if (!canRead) return <EmptyState title="Permission denied" description="No sea import access." />;

  const rows = q.data?.results ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Containers</h2>
          <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>Lifecycle advances one milestone at a time.</p>
        </div>
        {canWrite && (
          <Link to={hblFilter ? `/app/sea-import/operations/containers/new?hbl=${hblFilter}` : '/app/sea-import/operations/containers/new'}>
            <Button>New container</Button>
          </Link>
        )}
      </div>
      <div className="max-w-md">
        <Input placeholder="Search container / seal" value={search} onChange={(e) => setSearch(e.target.value)} />
      </div>
      {q.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>}
      {q.isError && <p className="text-red-500 text-sm">Failed to load containers.</p>}
      {!q.isLoading && rows.length === 0 && <EmptyState title="No containers" description="Register equipment against an HBL." />}
      {rows.length > 0 && (
        <div className={`rounded-xl border overflow-hidden ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <table className="w-full text-sm">
            <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
              <tr>
                <th className="text-left px-4 py-3">Container</th>
                <th className="text-left px-4 py-3">Size</th>
                <th className="text-left px-4 py-3">HBL</th>
                <th className="text-left px-4 py-3">Status</th>
                <th className="text-right px-4 py-3">Open</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                  <td className="px-4 py-3 font-mono">{r.container_no}</td>
                  <td className="px-4 py-3">{r.size_ft}</td>
                  <td className="px-4 py-3">{r.hbl}</td>
                  <td className="px-4 py-3">{r.status}</td>
                  <td className="px-4 py-3 text-right">
                    <Link className="text-sky-500 hover:underline" to={`/app/sea-import/operations/containers/${r.id}`}>
                      Track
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
