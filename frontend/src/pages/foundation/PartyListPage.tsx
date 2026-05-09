import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { foundationApi } from '@/api/foundation';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';

export function PartyListPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const [search, setSearch] = useState('');

  const canRead = isTenantOwner || permissions.includes('foundation.parties.read');
  const canWrite = isTenantOwner || permissions.includes('foundation.parties.write');

  const query = useQuery({
    queryKey: ['foundation', 'parties', search],
    queryFn: () => foundationApi.listParties({ search, page_size: 100 }),
    enabled: canRead,
  });

  const parties = useMemo(() => query.data?.results ?? [], [query.data]);

  if (!canRead) {
    return <EmptyState title="Permission denied" description="You do not have permission to view Party Master." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className={`text-3xl font-serif ${isDark ? 'text-white' : 'text-gray-900'}`}>Party Master</h1>
          <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
            Shared parties used by jobs, accounting, and operations.
          </p>
        </div>
        {canWrite && (
          <Link to="/app/foundation/parties/new">
            <Button>Create Party</Button>
          </Link>
        )}
      </div>

      <div className="max-w-md">
        <Input placeholder="Search by code/name/email" value={search} onChange={(e) => setSearch(e.target.value)} />
      </div>

      {query.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading parties...</p>}
      {query.isError && <p className="text-red-500">Failed to load parties.</p>}

      {!query.isLoading && !query.isError && parties.length === 0 && (
        <EmptyState title="No parties yet" description="Create your first party to start creating jobs." />
      )}

      {parties.length > 0 && (
        <div className={`rounded-xl border overflow-hidden ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <table className="w-full text-sm">
            <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
              <tr>
                <th className="text-left px-4 py-3">Code</th>
                <th className="text-left px-4 py-3">Display Name</th>
                <th className="text-left px-4 py-3">Classification</th>
                <th className="text-left px-4 py-3">Currency</th>
                <th className="text-left px-4 py-3">Status</th>
                {canWrite && <th className="text-right px-4 py-3">Actions</th>}
              </tr>
            </thead>
            <tbody>
              {parties.map((p) => (
                <tr key={p.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                  <td className="px-4 py-3 font-medium">{p.code}</td>
                  <td className="px-4 py-3">{p.display_name}</td>
                  <td className="px-4 py-3">{p.financial_classification}</td>
                  <td className="px-4 py-3">{p.currency_code}</td>
                  <td className="px-4 py-3">{p.is_active ? 'Active' : 'Inactive'}</td>
                  {canWrite && (
                    <td className="px-4 py-3 text-right">
                      <Link to={`/app/foundation/parties/${p.id}/edit`} className="text-indigo-500 hover:underline">
                        Edit
                      </Link>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
