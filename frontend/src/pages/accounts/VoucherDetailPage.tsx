import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { accountsApi } from '@/api/accounts';
import { Button } from '@/components/ui/Button';
import { useTheme } from '@/hooks/useTheme';
import { formatDecimalQuant } from '@/utils/money';
import { formatApiError } from '@/utils/apiError';
import { useState } from 'react';

export function VoucherDetailPage() {
  const { isDark } = useTheme();
  const { id: idParam } = useParams();
  const id = Number(idParam);
  const qc = useQueryClient();
  const [reverseNote, setReverseNote] = useState('');

  const q = useQuery({
    queryKey: ['accounts', 'voucher', id],
    queryFn: () => accountsApi.getVoucher(id),
    enabled: Number.isFinite(id),
  });

  const postMut = useMutation({
    mutationFn: () => accountsApi.postVoucher(id),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['accounts', 'voucher', id] });
      await qc.invalidateQueries({ queryKey: ['accounts', 'vouchers'] });
    },
  });

  const revMut = useMutation({
    mutationFn: () => accountsApi.reverseVoucher(id, reverseNote),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['accounts', 'voucher', id] });
      await qc.invalidateQueries({ queryKey: ['accounts', 'vouchers'] });
    },
  });

  const v = q.data;

  return (
    <div className="space-y-6 max-w-5xl">
      <div className="flex flex-wrap gap-3 items-center justify-between">
        <div>
          <Link to="/app/accounts/vouchers" className={`text-sm ${isDark ? 'text-indigo-400' : 'text-indigo-600'}`}>
            ← Vouchers
          </Link>
          <h2 className={`text-xl font-semibold mt-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>
            {v ? v.voucher_no : 'Voucher'}
          </h2>
        </div>
        <div className="flex flex-wrap gap-2">
          {v?.status === 'draft' && (
            <>
              <Link to={`/app/accounts/vouchers/${id}/edit`}>
                <Button type="button" variant="secondary">
                  Edit draft
                </Button>
              </Link>
              <Button type="button" isLoading={postMut.isPending} onClick={() => postMut.mutate()}>
                Post
              </Button>
            </>
          )}
          {v?.status === 'posted' && (
            <div className="flex flex-col gap-2 items-end">
              <input
                className="border rounded-lg px-2 py-2 text-sm bg-white text-gray-900 min-w-[240px]"
                placeholder="Reversal narration (optional)"
                value={reverseNote}
                onChange={(e) => setReverseNote(e.target.value)}
              />
              <Button type="button" variant="secondary" isLoading={revMut.isPending} onClick={() => revMut.mutate()}>
                Reverse
              </Button>
            </div>
          )}
        </div>
      </div>

      {q.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>}
      {postMut.isError && <p className="text-red-500 text-sm">{formatApiError(postMut.error)}</p>}
      {revMut.isError && <p className="text-red-500 text-sm">{formatApiError(revMut.error)}</p>}

      {v && (
        <div className={`rounded-xl border p-4 space-y-3 ${isDark ? 'border-gray-800 bg-gray-950/40' : 'border-gray-200 bg-white'}`}>
          <div className={`grid md:grid-cols-2 gap-2 text-sm ${isDark ? 'text-gray-300' : 'text-gray-700'}`}>
            <div>
              <span className="opacity-70">Type:</span> {v.voucher_type}
            </div>
            <div>
              <span className="opacity-70">Date:</span> {v.voucher_date}
            </div>
            <div>
              <span className="opacity-70">Status:</span> {v.status_display ?? v.status}
            </div>
            <div>
              <span className="opacity-70">Reference:</span> {v.reference_no || '—'}
            </div>
          </div>
          {v.narration && <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>{v.narration}</p>}

          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className={isDark ? 'text-gray-400' : 'text-gray-600'}>
                <tr>
                  <th className="text-left p-2">#</th>
                  <th className="text-left p-2">Account</th>
                  <th className="text-right p-2">Debit</th>
                  <th className="text-right p-2">Credit</th>
                  <th className="text-right p-2">Base DR</th>
                  <th className="text-right p-2">Base CR</th>
                </tr>
              </thead>
              <tbody>
                {v.lines.map((ln) => (
                  <tr key={ln.id ?? ln.line_no} className={isDark ? 'border-t border-gray-800' : 'border-t border-gray-100'}>
                    <td className="p-2">{ln.line_no}</td>
                    <td className="p-2 font-mono">{ln.account_code ?? `#${ln.account}`}</td>
                    <td className="p-2 text-right tabular-nums">{formatDecimalQuant(ln.debit)}</td>
                    <td className="p-2 text-right tabular-nums">{formatDecimalQuant(ln.credit)}</td>
                    <td className="p-2 text-right tabular-nums">{formatDecimalQuant(ln.amount_base_debit)}</td>
                    <td className="p-2 text-right tabular-nums">{formatDecimalQuant(ln.amount_base_credit)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
