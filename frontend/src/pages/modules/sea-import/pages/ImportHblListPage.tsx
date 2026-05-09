import { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { seaImportApi } from '@/api/seaImport';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';

export function ImportHblListPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const [searchParams] = useSearchParams();
  const mblFilter = searchParams.get('mbl') ?? '';
  const jobFilter = searchParams.get('job') ?? '';
  const [search, setSearch] = useState('');
  const canRead = isTenantOwner || permissions.includes('sea_import.read');
  const canWrite = isTenantOwner || permissions.includes('sea_import.write');

  const q = useQuery({
    queryKey: ['sea-import', 'hbls', search, mblFilter, jobFilter],
    queryFn: () =>
      seaImportApi.listHbls({
        search,
        mbl: mblFilter || undefined,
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
          <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>House bills of lading</h2>
          <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>Linked to booking job automatically.</p>
        </div>
        {canWrite && (
          <Link to={mblFilter ? `/app/sea-import/operations/hbls/new?mbl=${mblFilter}` : '/app/sea-import/operations/hbls/new'}>
            <Button>New HBL</Button>
          </Link>
        )}
      </div>
      <div className="max-w-md">
        <Input placeholder="Search HBL / job / consignee" value={search} onChange={(e) => setSearch(e.target.value)} />
      </div>
      {(mblFilter || jobFilter) && (
        <p className={`text-xs ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>
          Filters: {mblFilter && `MBL ${mblFilter}`} {jobFilter && `Job ${jobFilter}`}
        </p>
      )}
      {q.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>}
      {q.isError && <p className="text-red-500 text-sm">Failed to load HBLs.</p>}
      {!q.isLoading && rows.length === 0 && <EmptyState title="No HBLs" description="Register HBLs after MBL entry." />}
      {rows.length > 0 && (
        <div className={`rounded-xl border overflow-hidden ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <table className="w-full text-sm">
            <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
              <tr>
                <th className="text-left px-4 py-3">HBL</th>
                <th className="text-left px-4 py-3">MBL</th>
                <th className="text-left px-4 py-3">Job</th>
                <th className="text-right px-4 py-3">Open</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                  <td className="px-4 py-3 font-mono">{r.hbl_no}</td>
                  <td className="px-4 py-3">{r.mbl}</td>
                  <td className="px-4 py-3">{r.job_no ?? r.job}</td>
                  <td className="px-4 py-3 text-right">
                    <Link className="text-sky-500 hover:underline" to={`/app/sea-import/operations/hbls/${r.id}`}>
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
