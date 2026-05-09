import { useMemo, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { airExportApi } from '@/api/airExport';
import { opfinanceApi } from '@/api/opfinance';
import { JobProfitabilityCard } from '@/components/opfinance';
import { Button } from '@/components/ui/Button';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { formatApiError } from '@/utils/apiError';

const HAWB_FLOW = ['draft', 'booked', 'shipped', 'completed'] as const;
const TABS = ['overview', 'documents', 'expenses', 'invoices', 'profitability', 'history'] as const;
type TabId = (typeof TABS)[number];

interface HistoryRow {
  id: number;
  from_status: string;
  to_status: string;
  note?: string;
  created_at: string;
}

export function ExportHawbDetailPage() {
  const { id } = useParams();
  const hid = id ? Number(id) : NaN;
  const { isDark } = useTheme();
  const qc = useQueryClient();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('air_export.read');
  const canWrite = isTenantOwner || permissions.includes('air_export.write');
  const [tab, setTab] = useState<TabId>('overview');
  const [docHtml, setDocHtml] = useState<string | null>(null);

  const hawb = useQuery({
    queryKey: ['air-export', 'hawbs', hid],
    queryFn: () => airExportApi.getHawb(hid),
    enabled: canRead && Number.isFinite(hid),
  });

  const mawbId = hawb.data?.mawb;
  const manifest = useQuery({
    queryKey: ['air-export', 'manifest', mawbId],
    queryFn: () => airExportApi.getManifest(mawbId!),
    enabled: tab === 'documents' && mawbId != null,
  });

  const expenses = useQuery({
    queryKey: ['opfinance', 'expenses', 'job', hawb.data?.job],
    queryFn: () => opfinanceApi.listExpenses({ job: hawb.data!.job, page_size: 100 }),
    enabled: tab === 'expenses' && hawb.data?.job != null,
  });

  const invoices = useQuery({
    queryKey: ['opfinance', 'invoices', 'job', hawb.data?.job],
    queryFn: () => opfinanceApi.listInvoices({ job: hawb.data!.job, page_size: 100 }),
    enabled: tab === 'invoices' && hawb.data?.job != null,
  });

  const history = useQuery({
    queryKey: ['air-export', 'hawb-history', hid],
    queryFn: () => airExportApi.hawbStatusHistory(hid),
    enabled: tab === 'history' && Number.isFinite(hid),
  });

  const transitionMut = useMutation({
    mutationFn: ({ status, note }: { status: string; note?: string }) => airExportApi.transitionHawb(hid, status, note),
    onSuccess: async () => qc.invalidateQueries({ queryKey: ['air-export'] }),
  });

  const nextHawbStatus = useMemo(() => {
    const cur = hawb.data?.status;
    if (!cur) return null;
    const idx = HAWB_FLOW.indexOf(cur as (typeof HAWB_FLOW)[number]);
    if (idx < 0 || idx >= HAWB_FLOW.length - 1) return null;
    return HAWB_FLOW[idx + 1];
  }, [hawb.data?.status]);

  const expensePrefill = useMemo(() => {
    if (!hawb.data) return '';
    return `/app/opfinance/expenses/new?job=${hawb.data.job}&air_export_hawb=${hid}`;
  }, [hawb.data, hid]);

  const invoicePrefill = useMemo(() => {
    if (!hawb.data) return '';
    return `/app/opfinance/invoices/new?job=${hawb.data.job}&air_export_hawb=${hid}`;
  }, [hawb.data, hid]);

  if (!canRead) return <p className="text-red-500 text-sm">No access.</p>;
  if (!Number.isFinite(hid)) return <p className="text-red-500 text-sm">Invalid HAWB.</p>;

  const h = hawb.data;
  const histRows: HistoryRow[] = (history.data?.results as HistoryRow[]) ?? [];

  return (
    <div className="space-y-6 max-w-5xl">
      <div className="flex flex-wrap justify-between gap-3">
        <div>
          <Link to="/app/air-export/operations/hawbs" className="text-sm text-emerald-500 hover:underline">
            ← HAWBs
          </Link>
          <h2 className={`mt-2 text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
            {h?.hawb_no ?? `HAWB #${hid}`}
          </h2>
          {h && (
            <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
              Job{' '}
              <Link className="text-emerald-500 hover:underline" to={`/app/foundation/jobs/${h.job}`}>
                {h.job_no ?? h.job}
              </Link>{' '}
              · {h.status}
            </p>
          )}
        </div>
        {canWrite && h && (
          <Link to={`/app/air-export/operations/hawbs/${hid}/edit`}>
            <Button variant="secondary">Edit</Button>
          </Link>
        )}
      </div>

      <div className="flex flex-wrap gap-2 border-b pb-2 border-gray-700/30">
        {TABS.map((t) => (
          <button
            key={t}
            type="button"
            onClick={() => setTab(t)}
            className={`px-3 py-1.5 rounded-lg text-sm capitalize ${
              tab === t
                ? isDark
                  ? 'bg-emerald-900/40 text-emerald-200'
                  : 'bg-emerald-100 text-emerald-800'
                : isDark
                  ? 'text-gray-400 hover:bg-gray-800'
                  : 'text-gray-700 hover:bg-gray-100'
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      {hawb.isLoading && <p className="text-sm opacity-70">Loading…</p>}
      {hawb.isError && <p className="text-red-500 text-sm">Failed to load HAWB.</p>}

      {h && tab === 'overview' && (
        <div className="space-y-4">
          <dl className={`grid sm:grid-cols-2 gap-3 text-sm ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>
            <div>
              <dt className="text-xs uppercase opacity-70">MAWB</dt>
              <dd className="font-mono">{h.mawb_no ?? h.mawb}</dd>
            </div>
            <div>
              <dt className="text-xs uppercase opacity-70">Pieces / weight</dt>
              <dd>
                {h.pieces ?? '—'} · {h.weight ?? '—'}
              </dd>
            </div>
          </dl>
          {typeof h.cargo_details?.goods_description === 'string' && (
            <p className={`text-sm ${isDark ? 'text-gray-300' : 'text-gray-700'}`}>{h.cargo_details.goods_description}</p>
          )}
          {canWrite && nextHawbStatus && (
            <Button type="button" isLoading={transitionMut.isPending} onClick={() => transitionMut.mutate({ status: nextHawbStatus })}>
              Advance HAWB to {nextHawbStatus}
            </Button>
          )}
          {transitionMut.isError && <p className="text-red-500 text-sm">{formatApiError(transitionMut.error)}</p>}
        </div>
      )}

      {tab === 'documents' && h && (
        <div className="space-y-6">
          <div className="flex flex-wrap gap-2">
            <Button type="button" variant="secondary" onClick={() => airExportApi.getHawbDocument(hid).then((r) => setDocHtml(r.html))}>
              HAWB print
            </Button>
          </div>
          {docHtml && <iframe title="HAWB" className="w-full min-h-[320px] rounded-lg border border-gray-700/30" srcDoc={docHtml} />}
          <div>
            <h3 className={`font-medium mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>Cargo manifest (full MAWB)</h3>
            {manifest.isFetching && <p className="text-sm opacity-70">Loading manifest…</p>}
            {manifest.data?.html && (
              <iframe title="Manifest" className="w-full min-h-[360px] rounded-lg border border-gray-700/30" srcDoc={manifest.data.html} />
            )}
          </div>
        </div>
      )}

      {tab === 'expenses' && (
        <div className="space-y-4">
          <Link to={expensePrefill}>
            <Button>New expense for this HAWB</Button>
          </Link>
          {(expenses.data?.results ?? []).length === 0 && !expenses.isLoading && (
            <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>No operational expenses for this job.</p>
          )}
          <ul className="space-y-2 text-sm">
            {(expenses.data?.results ?? []).map((e) => (
              <li key={e.id}>
                <Link className="text-emerald-500 hover:underline" to={`/app/opfinance/expenses/${e.id}`}>
                  {e.expense_no}
                </Link>{' '}
                — {e.status_display || e.status}
              </li>
            ))}
          </ul>
        </div>
      )}

      {tab === 'invoices' && (
        <div className="space-y-4">
          <Link to={invoicePrefill}>
            <Button variant="secondary">New invoice for this HAWB</Button>
          </Link>
          <ul className="space-y-2 text-sm">
            {(invoices.data?.results ?? []).map((inv) => (
              <li key={inv.id}>
                <Link className="text-emerald-500 hover:underline" to={`/app/opfinance/invoices/${inv.id}`}>
                  {inv.invoice_no}
                </Link>{' '}
                — {inv.status_display || inv.status}
              </li>
            ))}
          </ul>
        </div>
      )}

      {tab === 'profitability' && h && (
        <JobProfitabilityCard initialJobId={h.job} initialHawb={h.hawb_no} initialAirExportHawbId={hid} />
      )}

      {tab === 'history' && (
        <div className="space-y-2 text-sm">
          {histRows.length === 0 && !history.isLoading && <p className="opacity-70">No transitions yet.</p>}
          {histRows.map((row) => (
            <div key={row.id} className={`rounded border p-3 ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
              <div className="text-xs opacity-70">{row.created_at}</div>
              <div>
                {row.from_status} → {row.to_status}
              </div>
              {row.note && <div className="mt-1">{row.note}</div>}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
