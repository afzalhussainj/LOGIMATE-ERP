import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { airExportApi } from '@/api/airExport';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';

export function ExportMawbListPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const [search, setSearch] = useState('');
  const canRead = isTenantOwner || permissions.includes('air_export.read');
  const canWrite = isTenantOwner || permissions.includes('air_export.write');

  const q = useQuery({
    queryKey: ['air-export', 'mawbs', search],
    queryFn: () => airExportApi.listMawbs({ search, page_size: 100 }),
    enabled: canRead,
  });

  if (!canRead) return <EmptyState title="Permission denied" description="No air export access." />;

  const rows = q.data?.results ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Export master airway bills</h2>
          <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>Requires an export job before registration.</p>
        </div>
        {canWrite && (
          <Link to="/app/air-export/operations/mawbs/new">
            <Button>New MAWB</Button>
          </Link>
        )}
      </div>
      <div className="max-w-md">
        <Input placeholder="Search MAWB / flight / route / job" value={search} onChange={(e) => setSearch(e.target.value)} />
      </div>
      {q.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>}
      {q.isError && <p className="text-red-500 text-sm">Failed to load MAWBs.</p>}
      {!q.isLoading && rows.length === 0 && (
        <EmptyState title="No MAWBs" description="Create a job in Foundation, then register an export MAWB." />
      )}
      {rows.length > 0 && (
        <div className={`rounded-xl border overflow-hidden ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <table className="w-full text-sm">
            <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
              <tr>
                <th className="text-left px-4 py-3">MAWB</th>
                <th className="text-left px-4 py-3">Job</th>
                <th className="text-left px-4 py-3">Flight</th>
                <th className="text-left px-4 py-3">Departure</th>
                <th className="text-left px-4 py-3">Status</th>
                <th className="text-left px-4 py-3">HAWBs</th>
                <th className="text-right px-4 py-3">Open</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                  <td className="px-4 py-3 font-mono">{r.mawb_no}</td>
                  <td className="px-4 py-3">{r.job_no ?? r.job}</td>
                  <td className="px-4 py-3">{r.flight_no || '—'}</td>
                  <td className="px-4 py-3">{r.departure_date || '—'}</td>
                  <td className="px-4 py-3">{r.status}</td>
                  <td className="px-4 py-3">{r.hawb_count}</td>
                  <td className="px-4 py-3 text-right">
                    <Link className="text-emerald-500 hover:underline" to={`/app/air-export/operations/mawbs/${r.id}`}>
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
