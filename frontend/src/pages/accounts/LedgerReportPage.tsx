import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { accountsApi } from '@/api/accounts';
import { foundationApi } from '@/api/foundation';
import { Button } from '@/components/ui/Button';
import { useTheme } from '@/hooks/useTheme';
import { formatDecimalQuant } from '@/utils/money';

export function LedgerReportPage() {
  const { isDark } = useTheme();
  const today = new Date().toISOString().slice(0, 10);
  const [dateFrom, setDateFrom] = useState(today);
  const [dateTo, setDateTo] = useState(today);
  const [account, setAccount] = useState('');
  const [party, setParty] = useState('');
  const [job, setJob] = useState('');
  const [branch, setBranch] = useState('');
  const [currency, setCurrency] = useState('');

  const chart = useQuery({ queryKey: ['accounts', 'chart'], queryFn: () => accountsApi.listChart() });
  const parties = useQuery({
    queryKey: ['foundation', 'parties', 'ledger'],
    queryFn: () => foundationApi.listParties({ page_size: 200 }),
  });
  const jobs = useQuery({
    queryKey: ['foundation', 'jobs', 'ledger'],
    queryFn: () => foundationApi.listJobs({ page_size: 200 }),
  });
  const currencies = useQuery({ queryKey: ['foundation', 'currencies'], queryFn: foundationApi.listCurrencies });

  const runQuery = useQuery({
    queryKey: ['accounts', 'ledger', dateFrom, dateTo, account, party, job, branch, currency],
    queryFn: () =>
      accountsApi.ledgerReport({
        date_from: dateFrom,
        date_to: dateTo,
        account: account || undefined,
        party: party || undefined,
        job: job || undefined,
        branch: branch || undefined,
        currency: currency || undefined,
      }),
    enabled: false,
  });

  return (
    <div className="space-y-4">
      <h2 className={`text-xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Ledger report</h2>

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
          <label className="block text-xs mb-1 opacity-70">Account</label>
          <select
            value={account}
            onChange={(e) => setAccount(e.target.value)}
            className="border rounded-lg px-2 py-2 text-sm bg-white text-gray-900 min-w-[160px]"
          >
            <option value="">All</option>
            {(chart.data?.results ?? []).map((a) => (
              <option key={a.id} value={a.id}>
                {a.code}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-xs mb-1 opacity-70">Party</label>
          <select
            value={party}
            onChange={(e) => setParty(e.target.value)}
            className="border rounded-lg px-2 py-2 text-sm bg-white text-gray-900 min-w-[140px]"
          >
            <option value="">All</option>
            {(parties.data?.results ?? []).map((p) => (
              <option key={p.id} value={p.id}>
                {p.code}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-xs mb-1 opacity-70">Job</label>
          <select
            value={job}
            onChange={(e) => setJob(e.target.value)}
            className="border rounded-lg px-2 py-2 text-sm bg-white text-gray-900 min-w-[140px]"
          >
            <option value="">All</option>
            {(jobs.data?.results ?? []).map((j) => (
              <option key={j.id} value={j.id}>
                {j.job_no}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-xs mb-1 opacity-70">Currency</label>
          <select
            value={currency}
            onChange={(e) => setCurrency(e.target.value)}
            className="border rounded-lg px-2 py-2 text-sm bg-white text-gray-900 min-w-[120px]"
          >
            <option value="">All</option>
            {(currencies.data ?? []).map((c) => (
              <option key={c.id} value={c.id}>
                {c.code}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-xs mb-1 opacity-70">Branch id</label>
          <input
            value={branch}
            onChange={(e) => setBranch(e.target.value)}
            placeholder="optional"
            className="border rounded-lg px-2 py-2 text-sm bg-white text-gray-900 w-24"
          />
        </div>
        <div className="flex items-end">
          <Button type="button" onClick={() => void runQuery.refetch()}>
            Run
          </Button>
        </div>
      </div>

      {runQuery.isFetching && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>}
      {runQuery.error && <p className="text-red-500 text-sm">Could not load ledger (need date range).</p>}

      <div className={`rounded-xl border overflow-x-auto ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
        <table className="min-w-full text-sm">
          <thead className={isDark ? 'bg-gray-900/80' : 'bg-gray-50'}>
            <tr>
              <th className="text-left p-2">Date</th>
              <th className="text-left p-2">Voucher</th>
              <th className="text-left p-2">Account</th>
              <th className="text-left p-2">Party</th>
              <th className="text-left p-2">Job</th>
              <th className="text-right p-2">Debit</th>
              <th className="text-right p-2">Credit</th>
              <th className="text-right p-2">Base DR</th>
              <th className="text-right p-2">Base CR</th>
            </tr>
          </thead>
          <tbody>
            {(runQuery.data?.results ?? []).map((r) => (
              <tr key={r.id} className={isDark ? 'border-t border-gray-800' : 'border-t border-gray-100'}>
                <td className="p-2 whitespace-nowrap">{r.entry_date}</td>
                <td className="p-2 font-mono">{r.voucher_no}</td>
                <td className="p-2">
                  {r.account_code} <span className="opacity-70">{r.account_name}</span>
                </td>
                <td className="p-2">{r.party_name ?? '—'}</td>
                <td className="p-2">{r.job_no ?? '—'}</td>
                <td className="p-2 text-right tabular-nums">{formatDecimalQuant(r.debit)}</td>
                <td className="p-2 text-right tabular-nums">{formatDecimalQuant(r.credit)}</td>
                <td className="p-2 text-right tabular-nums">{formatDecimalQuant(r.amount_base_debit)}</td>
                <td className="p-2 text-right tabular-nums">{formatDecimalQuant(r.amount_base_credit)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
