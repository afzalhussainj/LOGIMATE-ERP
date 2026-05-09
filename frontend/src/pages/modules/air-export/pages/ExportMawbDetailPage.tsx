import { useMemo, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { airExportApi } from '@/api/airExport';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { useOperationalLookups } from '@/pages/opfinance/useOperationalLookups';
import { formatApiError } from '@/utils/apiError';

const MAWB_FLOW = ['shipment_ready', 'mawb_received', 'booked', 'shipped', 'completed'] as const;

export function ExportMawbDetailPage() {
  const { id } = useParams();
  const mid = id ? Number(id) : NaN;
  const { isDark } = useTheme();
  const qc = useQueryClient();
  const lookups = useOperationalLookups();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('air_export.read');
  const canWrite = isTenantOwner || permissions.includes('air_export.write');

  const [docHtml, setDocHtml] = useState<string | null>(null);
  const [miCustomer, setMiCustomer] = useState(0);
  const [miCurrency, setMiCurrency] = useState(0);
  const [miRate, setMiRate] = useState('1');
  const [miAr, setMiAr] = useState(0);
  const [miRev, setMiRev] = useState(0);
  const [miLines, setMiLines] = useState<{ hawb_id: number; amount: string }[]>([{ hawb_id: 0, amount: '' }]);

  const mawb = useQuery({
    queryKey: ['air-export', 'mawbs', mid],
    queryFn: () => airExportApi.getMawb(mid),
    enabled: canRead && Number.isFinite(mid),
  });

  const hawbs = useQuery({
    queryKey: ['air-export', 'hawbs', 'mawb', mid],
    queryFn: () => airExportApi.listHawbs({ mawb: mid, page_size: 100 }),
    enabled: canRead && Number.isFinite(mid),
  });

  const transitionMut = useMutation({
    mutationFn: (status: string) => airExportApi.transitionMawb(mid, status),
    onSuccess: async () => qc.invalidateQueries({ queryKey: ['air-export'] }),
  });

  const masterInvMut = useMutation({
    mutationFn: () =>
      airExportApi.createMasterInvoice(mid, {
        customer_party: miCustomer,
        currency: miCurrency,
        exchange_rate: miRate,
        receivable_account: miAr,
        document_date: new Date().toISOString().slice(0, 10),
        invoice_kind: 'local',
        lines: miLines
          .filter((l) => l.hawb_id > 0 && l.amount.trim())
          .map((l) => ({
            hawb_id: l.hawb_id,
            revenue_account: miRev,
            amount: l.amount.trim(),
          })),
      }),
    onSuccess: async () => qc.invalidateQueries({ queryKey: ['opfinance', 'invoices'] }),
  });

  const nextMawbStatus = useMemo(() => {
    const cur = mawb.data?.status;
    if (!cur) return null;
    const idx = MAWB_FLOW.indexOf(cur as (typeof MAWB_FLOW)[number]);
    if (idx < 0 || idx >= MAWB_FLOW.length - 1) return null;
    return MAWB_FLOW[idx + 1];
  }, [mawb.data?.status]);

  const hawbRows = hawbs.data?.results ?? [];

  if (!canRead) return <p className="text-red-500 text-sm">No access.</p>;
  if (!Number.isFinite(mid)) return <p className="text-red-500 text-sm">Invalid MAWB.</p>;

  const row = mawb.data;

  return (
    <div className="space-y-6 max-w-5xl">
      <div className="flex flex-wrap justify-between gap-3">
        <div>
          <Link to="/app/air-export/operations/mawbs" className="text-sm text-emerald-500 hover:underline">
            ← MAWBs
          </Link>
          <h2 className={`mt-2 text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
            {row?.mawb_no ?? `MAWB #${mid}`}
          </h2>
          {row && (
            <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
              Status: <span className="font-mono">{row.status}</span> · Job{' '}
              <Link className="text-emerald-500 hover:underline" to={`/app/foundation/jobs/${row.job}`}>
                {row.job_no ?? row.job}
              </Link>
            </p>
          )}
        </div>
        {canWrite && row && (
          <Link to={`/app/air-export/operations/mawbs/${mid}/edit`}>
            <Button variant="secondary">Edit</Button>
          </Link>
        )}
      </div>

      {mawb.isLoading && <p className="text-sm opacity-70">Loading…</p>}
      {mawb.isError && <p className="text-red-500 text-sm">Failed to load MAWB.</p>}

      {row && (
        <dl className={`grid sm:grid-cols-2 gap-3 text-sm ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>
          <div>
            <dt className="text-xs uppercase opacity-70">Flight</dt>
            <dd>{row.flight_no || '—'}</dd>
          </div>
          <div>
            <dt className="text-xs uppercase opacity-70">Departure</dt>
            <dd>{row.departure_date || '—'}</dd>
          </div>
          <div>
            <dt className="text-xs uppercase opacity-70">Route</dt>
            <dd>
              {row.origin || '—'} → {row.destination || '—'}
            </dd>
          </div>
          <div>
            <dt className="text-xs uppercase opacity-70">Totals</dt>
            <dd>
              {row.total_pieces ?? '—'} pcs · {row.total_weight ?? '—'} kg
            </dd>
          </div>
        </dl>
      )}

      {canWrite && nextMawbStatus && (
        <div className="flex flex-wrap items-center gap-2">
          <Button type="button" isLoading={transitionMut.isPending} onClick={() => transitionMut.mutate(nextMawbStatus)}>
            Advance MAWB to {nextMawbStatus.replace(/_/g, ' ')}
          </Button>
          {transitionMut.isError && <span className="text-red-500 text-sm">{formatApiError(transitionMut.error)}</span>}
        </div>
      )}

      <div className="flex flex-wrap gap-2">
        <Button
          type="button"
          variant="secondary"
          onClick={async () => {
            const r = await airExportApi.getManifest(mid);
            setDocHtml(r.html);
          }}
        >
          Manifest
        </Button>
        <Button type="button" variant="secondary" onClick={() => airExportApi.getMawbDocument(mid).then((r) => setDocHtml(r.html))}>
          MAWB print
        </Button>
        <Button
          type="button"
          variant="secondary"
          onClick={() => airExportApi.getShipmentDetails(mid).then((r) => setDocHtml(r.html))}
        >
          Shipment details
        </Button>
        <Button type="button" variant="secondary" onClick={() => airExportApi.getPreAlert(mid).then((r) => setDocHtml(r.html))}>
          Pre-alert
        </Button>
        {canWrite && (
          <Link to={`/app/air-export/operations/hawbs/new?mawb=${mid}`}>
            <Button>Add HAWB</Button>
          </Link>
        )}
      </div>

      {docHtml && (
        <iframe title="Document" className="w-full min-h-[420px] rounded-lg border border-gray-700/30" srcDoc={docHtml} />
      )}

      {canWrite && hawbRows.length > 0 && !lookups.isLoading && (
        <div className={`space-y-4 rounded-xl border p-4 ${isDark ? 'border-gray-700' : 'border-gray-200'}`}>
          <h3 className={`font-medium ${isDark ? 'text-white' : 'text-gray-900'}`}>Master invoice (draft)</h3>
          <p className={`text-xs ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
            One revenue account applies to all lines; amounts should match each HAWB billing.
          </p>
          <div className="grid md:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs mb-1">Customer</label>
              <select
                className="w-full border rounded-lg px-2 py-2 bg-white text-gray-900 text-sm"
                value={miCustomer}
                onChange={(e) => setMiCustomer(Number(e.target.value))}
              >
                <option value={0}>Select</option>
                {lookups.parties.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.display_name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs mb-1">Currency</label>
              <select
                className="w-full border rounded-lg px-2 py-2 bg-white text-gray-900 text-sm"
                value={miCurrency}
                onChange={(e) => setMiCurrency(Number(e.target.value))}
              >
                <option value={0}>Select</option>
                {lookups.currencies.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.code}
                  </option>
                ))}
              </select>
            </div>
            <Input label="Exchange rate" value={miRate} onChange={(e) => setMiRate(e.target.value)} />
            <div>
              <label className="block text-xs mb-1">Receivable (AR)</label>
              <select
                className="w-full border rounded-lg px-2 py-2 bg-white text-gray-900 text-sm"
                value={miAr}
                onChange={(e) => setMiAr(Number(e.target.value))}
              >
                <option value={0}>Select</option>
                {lookups.receivableCandidates.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.code} — {a.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs mb-1">Revenue account</label>
              <select
                className="w-full border rounded-lg px-2 py-2 bg-white text-gray-900 text-sm"
                value={miRev}
                onChange={(e) => setMiRev(Number(e.target.value))}
              >
                <option value={0}>Select</option>
                {lookups.revenueAccounts.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.code} — {a.name}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div className="space-y-2">
            {miLines.map((ln, idx) => (
              <div key={idx} className="flex flex-wrap gap-2 items-end">
                <div className="flex-1 min-w-[180px]">
                  <label className="block text-xs mb-1">HAWB</label>
                  <select
                    className="w-full border rounded-lg px-2 py-2 bg-white text-gray-900 text-sm"
                    value={ln.hawb_id}
                    onChange={(e) => {
                      const v = Number(e.target.value);
                      setMiLines((prev) => prev.map((x, i) => (i === idx ? { ...x, hawb_id: v } : x)));
                    }}
                  >
                    <option value={0}>Select</option>
                    {hawbRows.map((h) => (
                      <option key={h.id} value={h.id}>
                        {h.hawb_no}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="w-32">
                  <Input
                    label="Amount"
                    value={ln.amount}
                    onChange={(e) => {
                      const v = e.target.value;
                      setMiLines((prev) => prev.map((x, i) => (i === idx ? { ...x, amount: v } : x)));
                    }}
                  />
                </div>
                <Button
                  type="button"
                  variant="secondary"
                  disabled={miLines.length <= 1}
                  onClick={() => setMiLines((prev) => prev.filter((_, i) => i !== idx))}
                >
                  ✕
                </Button>
              </div>
            ))}
            <Button type="button" variant="secondary" onClick={() => setMiLines((prev) => [...prev, { hawb_id: 0, amount: '' }])}>
              Add line
            </Button>
          </div>
          <Button
            type="button"
            isLoading={masterInvMut.isPending}
            disabled={miCustomer <= 0 || miCurrency <= 0 || miAr <= 0 || miRev <= 0}
            onClick={() => masterInvMut.mutate()}
          >
            Create master + child invoices
          </Button>
          {masterInvMut.isSuccess && (
            <p className="text-sm text-emerald-600">
              Created master total {masterInvMut.data.master_line_total} (children {masterInvMut.data.total_children})
            </p>
          )}
          {masterInvMut.isError && <p className="text-red-500 text-sm">{formatApiError(masterInvMut.error)}</p>}
        </div>
      )}

      <div>
        <h3 className={`text-lg font-medium mb-3 ${isDark ? 'text-white' : 'text-gray-900'}`}>House airway bills</h3>
        {hawbs.isLoading && <p className="text-sm opacity-70">Loading HAWBs…</p>}
        {hawbRows.length === 0 && !hawbs.isLoading && (
          <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>No HAWBs yet.</p>
        )}
        {hawbRows.length > 0 && (
          <div className={`rounded-xl border overflow-hidden ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
            <table className="w-full text-sm">
              <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
                <tr>
                  <th className="text-left px-4 py-2">HAWB</th>
                  <th className="text-left px-4 py-2">Job</th>
                  <th className="text-left px-4 py-2">Status</th>
                  <th className="text-right px-4 py-2">Open</th>
                </tr>
              </thead>
              <tbody>
                {hawbRows.map((h) => (
                  <tr key={h.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                    <td className="px-4 py-2 font-mono">{h.hawb_no}</td>
                    <td className="px-4 py-2">{h.job_no ?? h.job}</td>
                    <td className="px-4 py-2">{h.status}</td>
                    <td className="px-4 py-2 text-right">
                      <Link className="text-emerald-500 hover:underline" to={`/app/air-export/operations/hawbs/${h.id}`}>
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
    </div>
  );
}
