import { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { accountsApi } from '@/api/accounts';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { useTheme } from '@/hooks/useTheme';
import { formatDecimalQuant } from '@/utils/money';
import type { ChequeStatus } from '@/types/accounts';

export function ChequesPage() {
  const { isDark } = useTheme();
  const qc = useQueryClient();
  const [statusFilter, setStatusFilter] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [chequeNo, setChequeNo] = useState('');
  const [bankAccount, setBankAccount] = useState('');
  const [amount, setAmount] = useState('');
  const [issueDate, setIssueDate] = useState(new Date().toISOString().slice(0, 10));

  const list = useQuery({
    queryKey: ['accounts', 'cheques', statusFilter, dateFrom, dateTo],
    queryFn: () =>
      accountsApi.listCheques({
        ...(statusFilter ? { status: statusFilter } : {}),
        ...(dateFrom ? { date_from: dateFrom } : {}),
        ...(dateTo ? { date_to: dateTo } : {}),
      }),
  });

  const chart = useQuery({ queryKey: ['accounts', 'chart'], queryFn: () => accountsApi.listChart() });

  const bankAccounts = (chart.data?.results ?? []).filter((a) => a.account_type === 'asset');

  const createMut = useMutation({
    mutationFn: () =>
      accountsApi.createCheque({
        cheque_no: chequeNo,
        bank_account: Number(bankAccount),
        issue_date: issueDate,
        status: 'issued',
        amount,
      }),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['accounts', 'cheques'] });
      setChequeNo('');
      setAmount('');
    },
  });

  return (
    <div className="space-y-8">
      <h2 className={`text-xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Cheques</h2>

      <div className={`max-w-xl space-y-4 p-4 rounded-xl border ${isDark ? 'border-gray-800 bg-gray-950/40' : 'border-gray-200 bg-white'}`}>
        <h3 className={`font-medium ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>Issue cheque</h3>
        <Input label="Cheque no." value={chequeNo} onChange={(e) => setChequeNo(e.target.value)} />
        <div>
          <label className="block text-sm mb-1">Bank account (asset)</label>
          <select
            className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900"
            value={bankAccount}
            onChange={(e) => setBankAccount(e.target.value)}
          >
            <option value="">Select…</option>
            {bankAccounts.map((a) => (
              <option key={a.id} value={a.id}>
                {a.code} {a.name}
              </option>
            ))}
          </select>
        </div>
        <Input label="Issue date" type="date" value={issueDate} onChange={(e) => setIssueDate(e.target.value)} />
        <Input label="Amount" value={amount} onChange={(e) => setAmount(e.target.value)} placeholder="0.00" />
        <Button type="button" isLoading={createMut.isPending} onClick={() => createMut.mutate()}>
          Save cheque
        </Button>
      </div>

      <div className={`flex flex-wrap gap-3 p-4 rounded-xl border ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
        <div>
          <label className="block text-xs mb-1 opacity-70">Status</label>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="border rounded-lg px-2 py-2 text-sm bg-white text-gray-900"
          >
            <option value="">All</option>
            <option value="issued">Issued</option>
            <option value="pending">Pending</option>
            <option value="cleared">Cleared</option>
            <option value="cancelled">Cancelled</option>
          </select>
        </div>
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
      </div>

      <div className={`rounded-xl border overflow-x-auto ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
        <table className="min-w-full text-sm">
          <thead className={isDark ? 'bg-gray-900/80' : 'bg-gray-50'}>
            <tr>
              <th className="text-left p-2">No.</th>
              <th className="text-left p-2">Bank GL</th>
              <th className="text-left p-2">Date</th>
              <th className="text-right p-2">Amount</th>
              <th className="text-left p-2">Status</th>
            </tr>
          </thead>
          <tbody>
            {(list.data?.results ?? []).map((ch) => (
              <ChequeRow key={ch.id} ch={ch} isDark={isDark} />
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function ChequeRow({ ch, isDark }: { ch: import('@/types/accounts').Cheque; isDark: boolean }) {
  const qc = useQueryClient();
  const [status, setStatus] = useState<ChequeStatus>(ch.status);

  useEffect(() => {
    setStatus(ch.status);
  }, [ch.status]);

  const mut = useMutation({
    mutationFn: () => accountsApi.updateCheque(ch.id, { status }),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['accounts', 'cheques'] });
    },
  });

  return (
    <tr className={isDark ? 'border-t border-gray-800' : 'border-t border-gray-100'}>
      <td className="p-2 font-mono">{ch.cheque_no}</td>
      <td className="p-2">{ch.bank_account_code ?? ch.bank_account}</td>
      <td className="p-2">{ch.issue_date}</td>
      <td className="p-2 text-right tabular-nums">{formatDecimalQuant(ch.amount)}</td>
      <td className="p-2">
        <div className="flex gap-2 items-center">
          <select
            value={status}
            onChange={(e) => setStatus(e.target.value as ChequeStatus)}
            className="border rounded px-2 py-1 text-xs bg-white text-gray-900"
          >
            <option value="issued">Issued</option>
            <option value="pending">Pending</option>
            <option value="cleared">Cleared</option>
            <option value="cancelled">Cancelled</option>
          </select>
          <Button type="button" variant="secondary" className="!py-1 !px-3 !text-xs" isLoading={mut.isPending} onClick={() => mut.mutate()}>
            Update
          </Button>
        </div>
      </td>
    </tr>
  );
}
