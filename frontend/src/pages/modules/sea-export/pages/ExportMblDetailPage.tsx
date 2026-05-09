import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { seaExportApi } from '@/api/seaExport';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { formatApiError } from '@/utils/apiError';
import { useOperationalLookups } from '@/pages/opfinance/useOperationalLookups';

function openHtml(html: string) {
  const w = window.open('', '_blank');
  if (w) {
    w.document.write(html);
    w.document.close();
  }
}

export function ExportMblDetailPage() {
  const { id } = useParams();
  const pk = id ? Number(id) : NaN;
  const { isDark } = useTheme();
  const qc = useQueryClient();
  const lookups = useOperationalLookups();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('sea_export.read');
  const canWrite = isTenantOwner || permissions.includes('sea_export.write');

  const [miCustomer, setMiCustomer] = useState(0);
  const [miCurrency, setMiCurrency] = useState(0);
  const [miRate, setMiRate] = useState('1');
  const [miAr, setMiAr] = useState(0);
  const [miDate, setMiDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [miLines, setMiLines] = useState<{ hbl_id: number; revenue_account: number; amount: string; description: string }[]>([
    { hbl_id: 0, revenue_account: 0, amount: '', description: '' },
  ]);

  const mbl = useQuery({
    queryKey: ['sea-export', 'mbl', pk],
    queryFn: () => seaExportApi.getMbl(pk),
    enabled: canRead && Number.isFinite(pk),
  });

  const hbls = useQuery({
    queryKey: ['sea-export', 'hbls', 'mbl', pk],
    queryFn: () => seaExportApi.listHbls({ mbl: pk, page_size: 100 }),
    enabled: canRead && Number.isFinite(pk),
  });

  const blPrint = useMutation({
    mutationFn: () => seaExportApi.documentsBlPrint(pk),
    onSuccess: (d) => openHtml(d.html),
  });

  const manifest = useMutation({
    mutationFn: () => seaExportApi.documentsManifest(pk),
    onSuccess: (d) => openHtml(d.html),
  });

  const masterInv = useMutation({
    mutationFn: () =>
      seaExportApi.createMasterInvoice(pk, {
        customer_party: miCustomer,
        currency: miCurrency,
        exchange_rate: miRate,
        receivable_account: miAr,
        document_date: miDate,
        invoice_kind: 'local',
        lines: miLines
          .filter((l) => l.hbl_id > 0 && l.revenue_account > 0 && l.amount.trim())
          .map((l) => ({
            hbl_id: l.hbl_id,
            revenue_account: l.revenue_account,
            amount: l.amount.trim(),
            description: l.description.trim() || undefined,
          })),
      }),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['opfinance', 'invoices'] });
    },
  });

  if (!canRead) return <EmptyState title="Permission denied" description="No sea export access." />;
  if (!Number.isFinite(pk)) return <EmptyState title="Invalid MBL" description="Check the URL and try again." />;

  if (lookups.isLoading || mbl.isLoading) return <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>;
  if (mbl.isError || !mbl.data) return <p className="text-red-500 text-sm">MBL not found.</p>;

  const r = mbl.data;
  const hblOpts = hbls.data?.results ?? [];

  return (
    <div className="space-y-8">
      <div>
        <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>{r.mbl_no}</h2>
        <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          Booking {r.booking_no ?? r.booking} · Job {r.job_no ?? r.job}
        </p>
      </div>

      <div className="flex flex-wrap gap-3 text-sm">
        <Link className="text-sky-600 hover:underline dark:text-sky-400" to={`/app/sea-export/operations/hbls?mbl=${pk}`}>
          House bills
        </Link>
        <Link className="text-sky-600 hover:underline dark:text-sky-400" to={`/app/sea-export/operations/load-plans?mbl=${pk}`}>
          Load plans
        </Link>
        {canWrite && (
          <Link className="text-sky-600 hover:underline dark:text-sky-400" to={`/app/sea-export/operations/mbls/${pk}/edit`}>
            Edit MBL
          </Link>
        )}
      </div>

      {canWrite && (
        <div className={`rounded-xl border p-4 space-y-3 ${isDark ? 'border-gray-700' : 'border-gray-200'}`}>
          <h3 className={`font-semibold ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>Documents</h3>
          <div className="flex flex-wrap gap-2">
            <Button type="button" variant="secondary" disabled={blPrint.isPending} onClick={() => blPrint.mutate()}>
              BL print
            </Button>
            <Button type="button" variant="secondary" disabled={manifest.isPending} onClick={() => manifest.mutate()}>
              Cargo manifest
            </Button>
          </div>
          {(blPrint.isError || manifest.isError) && (
            <p className="text-red-500 text-xs">{formatApiError(blPrint.error ?? manifest.error)}</p>
          )}
        </div>
      )}

      <div>
        <h3 className={`font-semibold mb-2 ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>HBLs</h3>
        {hbls.isLoading && <p className="text-sm opacity-70">Loading HBLs…</p>}
        {(hblOpts ?? []).length === 0 && <p className={`text-sm ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>None yet.</p>}
        <ul className="space-y-1">
          {hblOpts.map((h) => (
            <li key={h.id}>
              <Link className="text-sky-500 hover:underline font-mono text-sm" to={`/app/sea-export/operations/hbls/${h.id}`}>
                {h.hbl_no}
              </Link>
            </li>
          ))}
        </ul>
      </div>

      {canWrite && (
        <div className={`rounded-xl border p-4 space-y-4 ${isDark ? 'border-gray-700' : 'border-gray-200'}`}>
          <h3 className={`font-semibold ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>Master invoice (multiple HBLs)</h3>
          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs mb-1">Customer party</label>
              <select
                className="w-full border rounded-lg px-3 py-2 bg-white text-gray-900 text-sm"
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
                className="w-full border rounded-lg px-3 py-2 bg-white text-gray-900 text-sm"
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
            <Input label="Document date" type="date" value={miDate} onChange={(e) => setMiDate(e.target.value)} />
            <div className="sm:col-span-2">
              <label className="block text-xs mb-1">Receivable (asset) account</label>
              <select
                className="w-full border rounded-lg px-3 py-2 bg-white text-gray-900 text-sm"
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
          </div>

          <div className="space-y-2">
            {miLines.map((line, idx) => (
              <div key={idx} className={`grid md:grid-cols-12 gap-2 items-end p-2 rounded-lg ${isDark ? 'bg-gray-900/50' : 'bg-gray-50'}`}>
                <div className="md:col-span-4">
                  <label className="block text-xs mb-1">HBL</label>
                  <select
                    className="w-full border rounded px-2 py-2 bg-white text-gray-900 text-sm"
                    value={line.hbl_id}
                    onChange={(e) => {
                      const v = Number(e.target.value);
                      setMiLines((prev) => prev.map((x, i) => (i === idx ? { ...x, hbl_id: v } : x)));
                    }}
                  >
                    <option value={0}>Select HBL</option>
                    {hblOpts.map((h) => (
                      <option key={h.id} value={h.id}>
                        {h.hbl_no}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="md:col-span-4">
                  <label className="block text-xs mb-1">Revenue GL</label>
                  <select
                    className="w-full border rounded px-2 py-2 bg-white text-gray-900 text-sm"
                    value={line.revenue_account}
                    onChange={(e) => {
                      const v = Number(e.target.value);
                      setMiLines((prev) => prev.map((x, i) => (i === idx ? { ...x, revenue_account: v } : x)));
                    }}
                  >
                    <option value={0}>Select</option>
                    {lookups.revenueAccounts.map((a) => (
                      <option key={a.id} value={a.id}>
                        {a.code}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="md:col-span-2">
                  <Input
                    label="Amount"
                    value={line.amount}
                    onChange={(e) => {
                      const v = e.target.value;
                      setMiLines((prev) => prev.map((x, i) => (i === idx ? { ...x, amount: v } : x)));
                    }}
                  />
                </div>
                <div className="md:col-span-2">
                  <Input
                    label="Description"
                    value={line.description}
                    onChange={(e) => {
                      const v = e.target.value;
                      setMiLines((prev) => prev.map((x, i) => (i === idx ? { ...x, description: v } : x)));
                    }}
                  />
                </div>
              </div>
            ))}
            <Button type="button" variant="ghost" onClick={() => setMiLines((p) => [...p, { hbl_id: 0, revenue_account: 0, amount: '', description: '' }])}>
              Add line
            </Button>
          </div>

          {masterInv.isError && <p className="text-red-500 text-sm">{formatApiError(masterInv.error)}</p>}
          {masterInv.isSuccess && (
            <p className="text-green-600 dark:text-green-400 text-sm">
              Created master + {masterInv.data.children.length} child invoice(s). Totals {masterInv.data.total_children}
            </p>
          )}

          <Button type="button" disabled={masterInv.isPending} onClick={() => masterInv.mutate()}>
            Create master invoice
          </Button>
        </div>
      )}
    </div>
  );
}
