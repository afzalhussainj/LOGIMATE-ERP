import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { accountsApi } from '@/api/accounts';
import { Button } from '@/components/ui/Button';
import { useTheme } from '@/hooks/useTheme';
import { formatDecimalQuant } from '@/utils/money';

export function TrialBalancePage() {
  const { isDark } = useTheme();
  const today = new Date().toISOString().slice(0, 10);
  const [dateFrom, setDateFrom] = useState(today);
  const [dateTo, setDateTo] = useState(today);
  const [branch, setBranch] = useState('');

  const runQuery = useQuery({
    queryKey: ['accounts', 'trial-balance', dateFrom, dateTo, branch],
    queryFn: () =>
      accountsApi.trialBalance({
        date_from: dateFrom,
        date_to: dateTo,
        branch: branch || undefined,
      }),
    enabled: false,
  });

  return (
    <div className="space-y-4">
      <h2 className={`text-xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Trial balance</h2>

      <div className={`flex flex-wrap gap-3 p-4 rounded-xl border ${isDark ? 'border-gray-800 bg-gray-950/40' : 'border-gray-200 bg-white'}`}>
        <div>
          <label className="block text-xs mb-1 opacity-70">Date from</label>
          <input
            type="date"
            value={dateFrom}
            onChange={(e) => setDateFrom(e.target.value)}
            className="border rounded-lg px-2 py-2 text-sm bg-white text-gray-900"
          />
        </div>
        <div>
          <label className="block text-xs mb-1 opacity-70">Date to</label>
          <input
            type="date"
            value={dateTo}
            onChange={(e) => setDateTo(e.target.value)}
            className="border rounded-lg px-2 py-2 text-sm bg-white text-gray-900"
          />
        </div>
        <div>
          <label className="block text-xs mb-1 opacity-70">Branch id</label>
          <input
            value={branch}
            onChange={(e) => setBranch(e.target.value)}
            placeholder="optional"
            className="border rounded-lg px-2 py-2 text-sm bg-white text-gray-900 w-28"
          />
        </div>
        <div className="flex items-end">
          <Button type="button" onClick={() => void runQuery.refetch()}>
            Run
          </Button>
        </div>
      </div>

      {runQuery.isFetching && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>}
      {runQuery.error && <p className="text-red-500 text-sm">Could not load trial balance.</p>}

      <div className={`rounded-xl border overflow-x-auto ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
        <table className="min-w-full text-sm">
          <thead className={isDark ? 'bg-gray-900/80' : 'bg-gray-50'}>
            <tr>
              <th className="text-left p-2">Account</th>
              <th className="text-right p-2">Debit</th>
              <th className="text-right p-2">Credit</th>
              <th className="text-right p-2">Balance</th>
            </tr>
          </thead>
          <tbody>
            {(runQuery.data?.results ?? []).map((r) => (
              <tr key={r.account_id} className={isDark ? 'border-t border-gray-800' : 'border-t border-gray-100'}>
                <td className="p-2">
                  <span className="font-mono">{r.account_code}</span>{' '}
                  <span className="opacity-80">{r.account_name}</span>
                </td>
                <td className="p-2 text-right tabular-nums">{formatDecimalQuant(r.debit_total)}</td>
                <td className="p-2 text-right tabular-nums">{formatDecimalQuant(r.credit_total)}</td>
                <td className="p-2 text-right tabular-nums">{formatDecimalQuant(r.balance)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
