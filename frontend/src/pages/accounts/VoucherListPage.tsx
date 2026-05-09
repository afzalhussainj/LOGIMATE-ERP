import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { accountsApi } from '@/api/accounts';
import { useTheme } from '@/hooks/useTheme';
import { useState } from 'react';

export function VoucherListPage() {
  const { isDark } = useTheme();
  const [status, setStatus] = useState('');
  const [voucherType, setVoucherType] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');

  const q = useQuery({
    queryKey: ['accounts', 'vouchers', status, voucherType, dateFrom, dateTo],
    queryFn: () =>
      accountsApi.listVouchers({
        ...(status ? { status } : {}),
        ...(voucherType ? { voucher_type: voucherType } : {}),
        ...(dateFrom ? { date_from: dateFrom } : {}),
        ...(dateTo ? { date_to: dateTo } : {}),
      }),
  });

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap justify-between gap-4 items-end">
        <h2 className={`text-xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Vouchers</h2>
        <Link
          to="/app/accounts/vouchers/new"
          className="text-sm font-medium px-4 py-2 rounded-lg bg-indigo-600 text-white"
        >
          New voucher
        </Link>
      </div>

      <div className={`flex flex-wrap gap-3 p-4 rounded-xl border ${isDark ? 'border-gray-800 bg-gray-950/40' : 'border-gray-200 bg-white'}`}>
        <div>
          <label className="block text-xs mb-1 opacity-70">Status</label>
          <select
            value={status}
            onChange={(e) => setStatus(e.target.value)}
            className="border rounded-lg px-2 py-2 text-sm bg-white text-gray-900"
          >
            <option value="">All</option>
            <option value="draft">Draft</option>
            <option value="posted">Posted</option>
            <option value="reversed">Reversed</option>
          </select>
        </div>
        <div>
          <label className="block text-xs mb-1 opacity-70">Type</label>
          <select
            value={voucherType}
            onChange={(e) => setVoucherType(e.target.value)}
            className="border rounded-lg px-2 py-2 text-sm bg-white text-gray-900"
          >
            <option value="">All</option>
            <option value="jv">JV</option>
            <option value="bpv">BPV</option>
            <option value="brv">BRV</option>
            <option value="cpv">CPV</option>
            <option value="crv">CRV</option>
            <option value="bank_book">Bank book</option>
            <option value="cash_book">Cash book</option>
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

      {q.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>}
      {q.error && <p className="text-red-500 text-sm">Unable to load vouchers.</p>}

      <div className={`rounded-xl border overflow-x-auto ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
        <table className="min-w-full text-sm">
          <thead className={isDark ? 'bg-gray-900/80' : 'bg-gray-50'}>
            <tr>
              <th className="text-left p-3">No.</th>
              <th className="text-left p-3">Type</th>
              <th className="text-left p-3">Date</th>
              <th className="text-left p-3">Status</th>
              <th className="text-left p-3"></th>
            </tr>
          </thead>
          <tbody>
            {(q.data?.results ?? []).map((v) => (
              <tr key={v.id} className={isDark ? 'border-t border-gray-800' : 'border-t border-gray-100'}>
                <td className="p-3 font-mono">{v.voucher_no}</td>
                <td className="p-3">{v.voucher_type}</td>
                <td className="p-3">{v.voucher_date}</td>
                <td className="p-3">{v.status_display ?? v.status}</td>
                <td className="p-3">
                  <Link className={isDark ? 'text-indigo-400' : 'text-indigo-600'} to={`/app/accounts/vouchers/${v.id}`}>
                    View
                  </Link>
                  {v.status === 'draft' && (
                    <>
                      {' · '}
                      <Link className={isDark ? 'text-indigo-400' : 'text-indigo-600'} to={`/app/accounts/vouchers/${v.id}/edit`}>
                        Edit
                      </Link>
                    </>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
