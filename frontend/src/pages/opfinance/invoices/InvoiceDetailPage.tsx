import { Link, useNavigate, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { opfinanceApi } from '@/api/opfinance';
import { Button } from '@/components/ui/Button';
import { PostCancelBar } from '@/components/opfinance';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { formatDecimalQuant } from '@/utils/money';
import { formatApiError } from '@/utils/apiError';

export function InvoiceDetailPage() {
  const { id } = useParams();
  const ix = id ? Number(id) : NaN;
  const navigate = useNavigate();
  const { isDark } = useTheme();
  const qc = useQueryClient();
  const { permissions, isTenantOwner } = useAuth();

  const canRead = isTenantOwner || permissions.includes('opfinance.invoice.read');
  const canWrite = isTenantOwner || permissions.includes('opfinance.invoice.write');
  const canPost = isTenantOwner || permissions.includes('opfinance.invoice.post');

  const q = useQuery({
    queryKey: ['opfinance', 'invoices', ix],
    queryFn: () => opfinanceApi.getInvoice(ix),
    enabled: canRead && Number.isFinite(ix),
  });

  const postMut = useMutation({
    mutationFn: () => opfinanceApi.postInvoice(ix),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['opfinance', 'invoices'] });
    },
  });

  const cancelMut = useMutation({
    mutationFn: () => opfinanceApi.cancelInvoice(ix),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['opfinance', 'invoices'] });
    },
  });

  const delMut = useMutation({
    mutationFn: () => opfinanceApi.deleteInvoice(ix),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['opfinance', 'invoices'] });
      navigate('/app/opfinance/invoices');
    },
  });

  if (!canRead) return <p className="text-red-500 text-sm">You do not have permission to view this invoice.</p>;
  if (!Number.isFinite(ix)) return <p className="text-red-500 text-sm">Invalid invoice id.</p>;

  const row = q.data;

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="flex flex-wrap gap-3 justify-between items-start">
        <div>
          <Link to="/app/opfinance/invoices" className="text-sm text-indigo-500 hover:underline">
            ← Invoices
          </Link>
          <h2 className={`mt-2 text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
            {row?.invoice_no ?? `Invoice #${ix}`}
          </h2>
          {row && (
            <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
              {row.status_display || row.status} · Job {row.job} · {row.module_type}
            </p>
          )}
        </div>
        {row?.status === 'draft' && canWrite && (
          <Link to={`/app/opfinance/invoices/${ix}/edit`}>
            <Button variant="secondary">Edit draft</Button>
          </Link>
        )}
      </div>

      {q.isLoading && <p className="text-sm opacity-70">Loading…</p>}
      {q.isError && <p className="text-red-500 text-sm">Could not load invoice.</p>}

      {row && (
        <>
          <dl className={`grid sm:grid-cols-2 gap-3 text-sm ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>
            <div>
              <dt className="text-xs uppercase opacity-70">Document date</dt>
              <dd>{row.document_date}</dd>
            </div>
            <div>
              <dt className="text-xs uppercase opacity-70">Customer party</dt>
              <dd>{row.customer_party}</dd>
            </div>
            <div>
              <dt className="text-xs uppercase opacity-70">Invoice kind</dt>
              <dd>{row.invoice_kind}</dd>
            </div>
            <div>
              <dt className="text-xs uppercase opacity-70">Consolidation role</dt>
              <dd>{row.consolidation_role}</dd>
            </div>
            <div>
              <dt className="text-xs uppercase opacity-70">Parent invoice</dt>
              <dd>{row.parent_invoice ?? '—'}</dd>
            </div>
            <div>
              <dt className="text-xs uppercase opacity-70">Currency / FX</dt>
              <dd>
                {row.currency} @ {row.exchange_rate}
              </dd>
            </div>
            <div>
              <dt className="text-xs uppercase opacity-70">Receivable account</dt>
              <dd>{row.receivable_account}</dd>
            </div>
            <div>
              <dt className="text-xs uppercase opacity-70">Posted voucher</dt>
              <dd>
                {row.posted_voucher ? (
                  <Link className="text-indigo-500 hover:underline" to={`/app/accounts/vouchers/${row.posted_voucher}`}>
                    Voucher #{row.posted_voucher}
                  </Link>
                ) : (
                  '—'
                )}
              </dd>
            </div>
          </dl>

          {row.narration && (
            <div>
              <div className={`text-xs uppercase opacity-70 mb-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
                Narration
              </div>
              <p className={`text-sm whitespace-pre-wrap ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>{row.narration}</p>
            </div>
          )}

          {row.shipment_refs && Object.keys(row.shipment_refs).length > 0 && (
            <div>
              <div className={`text-xs uppercase opacity-70 mb-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
                Shipment refs
              </div>
              <pre className={`text-xs overflow-x-auto p-3 rounded-lg ${isDark ? 'bg-gray-900' : 'bg-gray-50'}`}>
                {JSON.stringify(row.shipment_refs, null, 2)}
              </pre>
            </div>
          )}

          <div className={`rounded-xl border overflow-hidden ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
            <table className="w-full text-sm">
              <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
                <tr>
                  <th className="text-left px-4 py-2">#</th>
                  <th className="text-left px-4 py-2">Revenue GL</th>
                  <th className="text-left px-4 py-2">Description</th>
                  <th className="text-right px-4 py-2">Amount</th>
                  <th className="text-right px-4 py-2">Base</th>
                </tr>
              </thead>
              <tbody>
                {(row.lines ?? []).map((ln) => (
                  <tr key={ln.id ?? ln.line_no} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                    <td className="px-4 py-2">{ln.line_no}</td>
                    <td className="px-4 py-2 font-mono">{ln.revenue_account}</td>
                    <td className="px-4 py-2">{ln.description || '—'}</td>
                    <td className="px-4 py-2 text-right font-mono tabular-nums">{formatDecimalQuant(ln.amount)}</td>
                    <td className="px-4 py-2 text-right font-mono tabular-nums">
                      {ln.amount_base != null ? formatDecimalQuant(ln.amount_base) : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {canPost && (
            <PostCancelBar
              status={row.status}
              docLabel={`invoice ${row.invoice_no}`}
              onPost={() => postMut.mutateAsync()}
              onCancel={() => cancelMut.mutateAsync()}
              posting={postMut.isPending}
              cancelling={cancelMut.isPending}
            />
          )}
          {(postMut.isError || cancelMut.isError) && (
            <p className="text-red-500 text-sm">{formatApiError(postMut.error || cancelMut.error)}</p>
          )}

          {row.status === 'draft' && canWrite && (
            <div className="pt-4 border-t border-gray-800/20 dark:border-gray-700">
              <Button
                type="button"
                variant="secondary"
                isLoading={delMut.isPending}
                onClick={() => {
                  if (!window.confirm('Delete this draft invoice permanently?')) return;
                  void delMut.mutateAsync();
                }}
              >
                Delete draft
              </Button>
              {delMut.isError && <p className="text-red-500 text-sm mt-2">{formatApiError(delMut.error)}</p>}
            </div>
          )}
        </>
      )}
    </div>
  );
}
