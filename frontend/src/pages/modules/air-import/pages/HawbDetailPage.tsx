import { useMemo, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { airImportApi } from '@/api/airImport';
import { opfinanceApi } from '@/api/opfinance';
import { JobProfitabilityCard } from '@/components/opfinance';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { formatApiError } from '@/utils/apiError';

const TABS = ['overview', 'documents', 'expenses', 'invoices', 'profitability', 'history'] as const;
type TabId = (typeof TABS)[number];

export function HawbDetailPage() {
  const { id } = useParams();
  const hid = id ? Number(id) : NaN;
  const { isDark } = useTheme();
  const qc = useQueryClient();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('air_import.read');
  const canWrite = isTenantOwner || permissions.includes('air_import.write');
  const [tab, setTab] = useState<TabId>('overview');
  const [amdSubject, setAmdSubject] = useState('');
  const [amdBody, setAmdBody] = useState('');
  const [amdSnap, setAmdSnap] = useState('');

  const hawb = useQuery({
    queryKey: ['air-import', 'hawbs', hid],
    queryFn: () => airImportApi.getHawb(hid),
    enabled: canRead && Number.isFinite(hid),
  });

  const mawbId = hawb.data?.mawb;
  const manifest = useQuery({
    queryKey: ['air-import', 'manifest', mawbId],
    queryFn: () => airImportApi.getManifest(mawbId!),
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

  const amendments = useQuery({
    queryKey: ['air-import', 'amendments', 'hawb', hid],
    queryFn: () => airImportApi.listAmendments({ hawb: hid, page_size: 50 }),
    enabled: tab === 'documents' && Number.isFinite(hid),
  });

  const history = useQuery({
    queryKey: ['air-import', 'hawb-history', hid],
    queryFn: () => airImportApi.hawbStatusHistory(hid),
    enabled: tab === 'history' && Number.isFinite(hid),
  });

  const transitionMut = useMutation({
    mutationFn: ({ status, note }: { status: string; note?: string }) =>
      airImportApi.transitionHawb(hid, status, note),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['air-import'] });
    },
  });

  const genDoMut = useMutation({
    mutationFn: () => airImportApi.generateDeliveryOrder(hid, ''),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['air-import'] });
    },
  });

  const amdMut = useMutation({
    mutationFn: () =>
      airImportApi.createAmendment({
        hawb: hid,
        subject: amdSubject,
        body: amdBody,
        previous_snapshot: amdSnap ? { note: amdSnap } : {},
      }),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['air-import', 'amendments'] });
      setAmdSubject('');
      setAmdBody('');
      setAmdSnap('');
    },
  });

  const expensePrefill = useMemo(() => {
    if (!hawb.data) return '';
    const j = hawb.data.job;
    return `/app/opfinance/expenses/new?job=${j}&air_import_hawb=${hid}`;
  }, [hawb.data, hid]);

  const invoicePrefill = useMemo(() => {
    if (!hawb.data) return '';
    return `/app/opfinance/invoices/new?job=${hawb.data.job}&air_import_hawb=${hid}`;
  }, [hawb.data, hid]);

  if (!canRead) return <p className="text-red-500 text-sm">No access.</p>;
  if (!Number.isFinite(hid)) return <p className="text-red-500 text-sm">Invalid HAWB.</p>;

  const h = hawb.data;

  return (
    <div className="space-y-6 max-w-5xl">
      <div className="flex flex-wrap justify-between gap-3">
        <div>
          <Link to="/app/air-import/operations/hawbs" className="text-sm text-indigo-500 hover:underline">
            ← HAWBs
          </Link>
          <h2 className={`mt-2 text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
            {h?.hawb_no ?? `HAWB #${hid}`}
          </h2>
          {h && (
            <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
              Job {h.job_no ?? h.job} · {h.status_display || h.status}
            </p>
          )}
        </div>
        {canWrite && h && (
          <Link to={`/app/air-import/operations/hawbs/${hid}/edit`}>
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
                  ? 'bg-indigo-900/40 text-indigo-200'
                  : 'bg-indigo-100 text-indigo-800'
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
              <dt className="text-xs uppercase opacity-70">Job</dt>
              <dd>
                <Link className="text-indigo-500 hover:underline" to={`/app/foundation/jobs/${h.job}`}>
                  {h.job_no ?? h.job}
                </Link>
              </dd>
            </div>
            <div>
              <dt className="text-xs uppercase opacity-70">Pieces / weight</dt>
              <dd>
                {h.pieces ?? '—'} · {h.weight ?? '—'}
              </dd>
            </div>
          </dl>
          {canWrite && (
            <div className="flex flex-wrap gap-2">
              {h.status === 'created' && (
                <Button type="button" isLoading={transitionMut.isPending} onClick={() => transitionMut.mutate({ status: 'arrived' })}>
                  Mark arrived / cleared
                </Button>
              )}
              {h.status === 'arrived' && (
                <Button type="button" isLoading={transitionMut.isPending} onClick={() => transitionMut.mutate({ status: 'delivered' })}>
                  Mark delivered
                </Button>
              )}
            </div>
          )}
          {transitionMut.isError && <p className="text-red-500 text-sm">{formatApiError(transitionMut.error)}</p>}
        </div>
      )}

      {tab === 'documents' && h && (
        <div className="space-y-6">
          <div>
            <h3 className={`font-medium mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>Cargo manifest (MAWB)</h3>
            {manifest.isFetching && <p className="text-sm opacity-70">Loading manifest…</p>}
            {manifest.data?.html && (
              <iframe title="Manifest" className="w-full min-h-[360px] rounded-lg border border-gray-700/30" srcDoc={manifest.data.html} />
            )}
          </div>
          <div>
            <h3 className={`font-medium mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>Delivery order</h3>
            <Button type="button" isLoading={genDoMut.isPending} onClick={() => genDoMut.mutate()}>
              Generate delivery order
            </Button>
            {genDoMut.data?.html && (
              <iframe title="DO" className="w-full min-h-[280px] mt-4 rounded-lg border border-gray-700/30" srcDoc={genDoMut.data.html} />
            )}
            {genDoMut.isError && <p className="text-red-500 text-sm mt-2">{formatApiError(genDoMut.error)}</p>}
          </div>
          <div>
            <h3 className={`font-medium mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>Amendment letter</h3>
            <div className="space-y-3 max-w-xl">
              <Input label="Subject" value={amdSubject} onChange={(e) => setAmdSubject(e.target.value)} />
              <div>
                <label className="block text-sm mb-1">Body</label>
                <textarea
                  className="w-full border rounded-lg px-3 py-2 bg-white text-gray-900 min-h-[100px]"
                  value={amdBody}
                  onChange={(e) => setAmdBody(e.target.value)}
                />
              </div>
              <Input
                label="Previous snapshot (short note)"
                value={amdSnap}
                onChange={(e) => setAmdSnap(e.target.value)}
                placeholder="optional"
              />
              <Button type="button" isLoading={amdMut.isPending} onClick={() => amdMut.mutate()}>
                Save amendment
              </Button>
              {amdMut.isError && <p className="text-red-500 text-sm">{formatApiError(amdMut.error)}</p>}
            </div>
            <div className="mt-6">
              <h4 className="text-sm font-medium mb-2 opacity-80">History</h4>
              {(amendments.data?.results ?? []).length === 0 && <p className="text-sm opacity-70">No amendments yet.</p>}
              <ul className="space-y-2 text-sm">
                {(amendments.data?.results ?? []).map((a) => (
                  <li key={a.id} className={`rounded border p-3 ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
                    <div className="font-mono text-xs">{a.amendment_no}</div>
                    <div>{a.subject}</div>
                  </li>
                ))}
              </ul>
            </div>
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
                <Link className="text-indigo-500 hover:underline" to={`/app/opfinance/expenses/${e.id}`}>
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
                <Link className="text-indigo-500 hover:underline" to={`/app/opfinance/invoices/${inv.id}`}>
                  {inv.invoice_no}
                </Link>{' '}
                — {inv.status_display || inv.status}
              </li>
            ))}
          </ul>
        </div>
      )}

      {tab === 'profitability' && h && (
        <JobProfitabilityCard initialJobId={h.job} initialHawb={h.hawb_no} />
      )}

      {tab === 'history' && (
        <div className="space-y-2 text-sm">
          {(history.data?.results ?? []).length === 0 && !history.isLoading && <p className="opacity-70">No transitions yet.</p>}
          {(history.data?.results ?? []).map((row) => (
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
