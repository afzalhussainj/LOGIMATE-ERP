import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { opfinanceApi } from '@/api/opfinance';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';

export function ExpenseListPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const [search, setSearch] = useState('');

  const canRead = isTenantOwner || permissions.includes('opfinance.expense.read');
  const canWrite = isTenantOwner || permissions.includes('opfinance.expense.write');

  const query = useQuery({
    queryKey: ['opfinance', 'expenses', search],
    queryFn: () => opfinanceApi.listExpenses({ search, page_size: 100 }),
    enabled: canRead,
  });

  if (!canRead) {
    return <EmptyState title="Permission denied" description="You do not have permission to view operational expenses." />;
  }

  const rows = query.data?.results ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Expenses</h2>
          <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
            Vendor costs linked to jobs; post to create payable and expense ledger entries.
          </p>
        </div>
        {canWrite && (
          <Link to="/app/opfinance/expenses/new">
            <Button>New expense</Button>
          </Link>
        )}
      </div>

      <div className="max-w-md">
        <Input
          placeholder="Search expense no / vendor ref / narration"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      {query.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>}
      {query.isError && <p className="text-red-500 text-sm">Failed to load expenses.</p>}

      {!query.isLoading && !query.isError && rows.length === 0 && (
        <EmptyState title="No expenses" description="Create a draft expense with manual lines, then post to the ledger." />
      )}

      {rows.length > 0 && (
        <div className={`rounded-xl border overflow-hidden ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <table className="w-full text-sm">
            <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
              <tr>
                <th className="text-left px-4 py-3">Expense no</th>
                <th className="text-left px-4 py-3">Date</th>
                <th className="text-left px-4 py-3">Job</th>
                <th className="text-left px-4 py-3">Module</th>
                <th className="text-left px-4 py-3">Status</th>
                <th className="text-right px-4 py-3">Open</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                  <td className="px-4 py-3 font-mono">{row.expense_no}</td>
                  <td className="px-4 py-3">{row.document_date}</td>
                  <td className="px-4 py-3">{row.job}</td>
                  <td className="px-4 py-3">{row.module_type}</td>
                  <td className="px-4 py-3">{row.status_display || row.status}</td>
                  <td className="px-4 py-3 text-right">
                    <Link to={`/app/opfinance/expenses/${row.id}`} className="text-indigo-500 hover:underline">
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
