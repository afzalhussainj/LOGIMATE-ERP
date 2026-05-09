import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { customClearanceApi } from '@/api/customClearance';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';

export function JobSheetListPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const [search, setSearch] = useState('');
  const canRead = isTenantOwner || permissions.includes('custom_clearance.read');
  const canWrite = isTenantOwner || permissions.includes('custom_clearance.write');

  const q = useQuery({
    queryKey: ['custom-clearance', 'job-sheets', search],
    queryFn: () => customClearanceApi.listJobSheets({ search, page_size: 100 }),
    enabled: canRead,
  });

  if (!canRead) return <EmptyState title="Permission denied" description="No custom clearance access." />;

  const rows = q.data?.results ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Clearance job sheets</h2>
          <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
            Core operational screen — each sheet owns one foundation job (multiple GDs allowed).
          </p>
        </div>
        {canWrite && (
          <Link to="/app/custom-clearance/operations/job-sheets/new">
            <Button>New job sheet</Button>
          </Link>
        )}
      </div>
      <div className="max-w-md">
        <Input placeholder="Search job no / refs / vessel" value={search} onChange={(e) => setSearch(e.target.value)} />
      </div>
      {q.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>}
      {q.isError && <p className="text-red-500 text-sm">Failed to load job sheets.</p>}
      {!q.isLoading && rows.length === 0 && (
        <EmptyState title="No job sheets" description="Create a sheet to record clearance for a customer job." />
      )}
      {rows.length > 0 && (
        <div className={`rounded-xl border overflow-hidden ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <table className="w-full text-sm">
            <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
              <tr>
                <th className="text-left px-4 py-3">Job</th>
                <th className="text-left px-4 py-3">Customer</th>
                <th className="text-left px-4 py-3">Sheet date</th>
                <th className="text-right px-4 py-3">Open</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                  <td className="px-4 py-3 font-mono">{r.job_no}</td>
                  <td className="px-4 py-3">{r.customer_name ?? '—'}</td>
                  <td className="px-4 py-3">{r.job_date}</td>
                  <td className="px-4 py-3 text-right">
                    <Link className="text-emerald-500 hover:underline" to={`/app/custom-clearance/operations/job-sheets/${r.id}`}>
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
