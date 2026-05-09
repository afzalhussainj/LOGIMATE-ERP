import { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { seaExportApi } from '@/api/seaExport';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';

export function ExportMblListPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const [search, setSearch] = useState('');
  const [sp] = useSearchParams();
  const bookingFilter = sp.get('booking') ?? '';

  const canRead = isTenantOwner || permissions.includes('sea_export.read');
  const canWrite = isTenantOwner || permissions.includes('sea_export.write');

  const q = useQuery({
    queryKey: ['sea-export', 'mbls', search],
    queryFn: () => seaExportApi.listMbls({ search, page_size: 100 }),
    enabled: canRead,
  });

  if (!canRead) return <EmptyState title="Permission denied" description="No sea export access." />;

  const rows = q.data?.results ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Master BL</h2>
          <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>Manual MBL number; ties to booking job.</p>
        </div>
        {canWrite && (
          <Link to={bookingFilter ? `/app/sea-export/operations/mbls/new?booking=${bookingFilter}` : '/app/sea-export/operations/mbls/new'}>
            <Button>New MBL</Button>
          </Link>
        )}
      </div>
      <div className="max-w-md">
        <Input placeholder="Search MBL / voyage / booking" value={search} onChange={(e) => setSearch(e.target.value)} />
      </div>
      {q.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>}
      {q.isError && <p className="text-red-500 text-sm">Failed to load MBLs.</p>}
      {!q.isLoading && rows.length === 0 && <EmptyState title="No MBLs" description="Create an MBL after booking exists." />}
      {rows.length > 0 && (
        <div className={`rounded-xl border overflow-hidden ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <table className="w-full text-sm">
            <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
              <tr>
                <th className="text-left px-4 py-3">MBL</th>
                <th className="text-left px-4 py-3">Booking</th>
                <th className="text-left px-4 py-3">HBLs</th>
                <th className="text-right px-4 py-3">Open</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                  <td className="px-4 py-3 font-mono">{r.mbl_no}</td>
                  <td className="px-4 py-3">{r.booking_no ?? r.booking}</td>
                  <td className="px-4 py-3">{r.hbl_count ?? '—'}</td>
                  <td className="px-4 py-3 text-right">
                    <Link className="text-sky-500 hover:underline" to={`/app/sea-export/operations/mbls/${r.id}`}>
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
