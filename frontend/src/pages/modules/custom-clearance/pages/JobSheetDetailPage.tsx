import { useMemo, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { customClearanceApi } from '@/api/customClearance';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { JobProfitabilityCard } from '@/components/opfinance';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { formatApiError } from '@/utils/apiError';
import { API_BASE_URL } from '@/utils/constants';
import type { ClearanceCostingKind, GoodsDeclaration } from '@/types/customClearance';

function apiHref(path: string): string {
  const base = API_BASE_URL.replace(/\/$/, '');
  const suffix = path.startsWith('/') ? path : `/${path}`;
  if (/\/v\d+$/.test(base)) return `${base}${suffix}`;
  return `${base}/v1${suffix}`;
}

export function JobSheetDetailPage() {
  const { id: sid } = useParams();
  const sheetId = Number(sid);
  const { isDark } = useTheme();
  const qc = useQueryClient();

  const sheet = useQuery({
    queryKey: ['custom-clearance', 'job-sheet', sheetId],
    queryFn: () => customClearanceApi.getJobSheet(sheetId),
    enabled: Number.isFinite(sheetId),
  });

  const gds = useQuery({
    queryKey: ['custom-clearance', 'gds', sheetId],
    queryFn: () => customClearanceApi.listGoodsDeclarations({ job_sheet: sheetId, page_size: 100 }),
    enabled: Number.isFinite(sheetId),
  });

  const costing = useQuery({
    queryKey: ['custom-clearance', 'costing', sheetId],
    queryFn: () => customClearanceApi.listCostingLines({ job_sheet: sheetId, page_size: 200 }),
    enabled: Number.isFinite(sheetId),
  });

  const [selectedGdId, setSelectedGdId] = useState<number | null>(null);
  const selectedGd = useMemo(
    () => (gds.data?.results ?? []).find((g) => g.id === selectedGdId) ?? null,
    [gds.data?.results, selectedGdId]
  );

  const challansGd = useQuery({
    queryKey: ['custom-clearance', 'challans', selectedGdId],
    queryFn: () => customClearanceApi.listChallans({ goods_declaration: selectedGdId!, page_size: 200 }),
    enabled: selectedGdId != null,
  });

  const challansForGd = challansGd.data?.results ?? [];

  const [newGd, setNewGd] = useState({ gd_no: '', gd_date: new Date().toISOString().slice(0, 10) });
  const [dutyForm, setDutyForm] = useState({ duty_amount: '', taxes_amount: '', other_charges: '', override_reason: '' });
  const [clearRef, setClearRef] = useState('');
  const [challanForm, setChallanForm] = useState({
    challan_no: '',
    bank_name: '',
    payment_date: new Date().toISOString().slice(0, 10),
    amount: '',
  });
  const [costForm, setCostForm] = useState<{ kind: ClearanceCostingKind; description: string; amount: string }>({
    kind: 'cost',
    description: '',
    amount: '',
  });
  const [hsForm, setHsForm] = useState({ description: '', hs_code: '' });

  const syncDutyFromGd = (g: GoodsDeclaration | null) => {
    if (!g) {
      setDutyForm({ duty_amount: '', taxes_amount: '', other_charges: '', override_reason: '' });
      return;
    }
    setDutyForm({
      duty_amount: g.duty_amount,
      taxes_amount: g.taxes_amount,
      other_charges: g.other_charges,
      override_reason: '',
    });
  };

  const createGd = useMutation({
    mutationFn: () =>
      customClearanceApi.createGoodsDeclaration({
        job_sheet: sheetId,
        gd_no: newGd.gd_no.trim(),
        gd_date: newGd.gd_date,
      }),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['custom-clearance', 'gds', sheetId] });
      await qc.invalidateQueries({ queryKey: ['custom-clearance', 'summary'] });
      setNewGd({ gd_no: '', gd_date: new Date().toISOString().slice(0, 10) });
    },
  });

  const patchDuty = useMutation({
    mutationFn: () =>
      customClearanceApi.updateGoodsDeclaration(selectedGdId!, {
        duty_amount: dutyForm.duty_amount,
        taxes_amount: dutyForm.taxes_amount,
        other_charges: dutyForm.other_charges,
        duty_override_reason: dutyForm.override_reason.trim(),
      }),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['custom-clearance', 'gds', sheetId] });
    },
  });

  const recordClear = useMutation({
    mutationFn: () => customClearanceApi.recordCleared(selectedGdId!, clearRef.trim()),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['custom-clearance', 'gds', sheetId] });
      setClearRef('');
    },
  });

  const addChallan = useMutation({
    mutationFn: () =>
      customClearanceApi.createChallan({
        goods_declaration: selectedGdId!,
        challan_no: challanForm.challan_no.trim(),
        bank_name: challanForm.bank_name.trim(),
        payment_date: challanForm.payment_date,
        amount: challanForm.amount,
      }),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['custom-clearance', 'challans', selectedGdId] });
      setChallanForm({
        challan_no: '',
        bank_name: '',
        payment_date: new Date().toISOString().slice(0, 10),
        amount: '',
      });
    },
  });

  const addCostLine = useMutation({
    mutationFn: () =>
      customClearanceApi.createCostingLine({
        job_sheet: sheetId,
        kind: costForm.kind,
        description: costForm.description.trim(),
        amount: costForm.amount,
      }),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['custom-clearance', 'costing', sheetId] });
      await qc.invalidateQueries({ queryKey: ['custom-clearance', 'job-sheet', sheetId] });
      setCostForm({ kind: 'cost', description: '', amount: '' });
    },
  });

  const delCost = useMutation({
    mutationFn: (lineId: number) => customClearanceApi.deleteCostingLine(lineId),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['custom-clearance', 'costing', sheetId] });
      await qc.invalidateQueries({ queryKey: ['custom-clearance', 'job-sheet', sheetId] });
    },
  });

  const addHsItem = useMutation({
    mutationFn: () =>
      customClearanceApi.createGdItem({
        goods_declaration: selectedGdId!,
        description: hsForm.description.trim(),
        hs_code: hsForm.hs_code.trim(),
      }),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['custom-clearance', 'gds', sheetId] });
      setHsForm({ description: '', hs_code: '' });
    },
  });

  const delHsItem = useMutation({
    mutationFn: (itemId: number) => customClearanceApi.deleteGdItem(itemId),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['custom-clearance', 'gds', sheetId] });
    },
  });

  if (!Number.isFinite(sheetId)) return <EmptyState title="Invalid sheet" description="Bad URL." />;
  if (sheet.isLoading) return <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>;
  if (sheet.isError || !sheet.data) return <EmptyState title="Not found" description="Job sheet missing." />;

  const s = sheet.data;
  const summary = s.costing_summary;

  return (
    <div className="space-y-10">
      <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-4">
        <div>
          <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Job sheet {s.job_no}</h2>
          <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
            Customer {s.customer_name ?? '—'} · Sheet date {s.job_date}
          </p>
          <p className={`text-xs mt-2 ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>
            Linked foundation job #{s.job}. Use Operational finance for posted expenses/invoices attached to this sheet.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <a
            className="inline-flex items-center justify-center rounded-lg border px-4 py-2 text-sm font-medium border-gray-600 text-gray-200 hover:bg-gray-800"
            href={apiHref(customClearanceApi.jobSheetReportUrl(sheetId, 'html'))}
            target="_blank"
            rel="noreferrer"
          >
            Print job sheet
          </a>
          <Link
            to={`/app/opfinance/expenses/new?job=${s.job}&clearance_job_sheet=${sheetId}`}
            className="inline-flex items-center justify-center rounded-lg bg-emerald-600 text-white px-4 py-2 text-sm font-medium hover:bg-emerald-700"
          >
            New expense (linked)
          </Link>
          <Link
            to={`/app/opfinance/invoices/new?job=${s.job}&clearance_job_sheet=${sheetId}`}
            className="inline-flex items-center justify-center rounded-lg bg-indigo-600 text-white px-4 py-2 text-sm font-medium hover:bg-indigo-700"
          >
            New invoice (linked)
          </Link>
        </div>
      </div>

      {summary && (
        <div className={`rounded-xl border p-4 grid sm:grid-cols-3 gap-3 text-sm ${isDark ? 'border-gray-700' : 'border-gray-200'}`}>
          <div>
            <div className="text-xs uppercase opacity-70">Costing — costs</div>
            <div className="font-mono">{summary.total_cost}</div>
          </div>
          <div>
            <div className="text-xs uppercase opacity-70">Costing — revenue</div>
            <div className="font-mono">{summary.total_revenue}</div>
          </div>
          <div>
            <div className="text-xs uppercase opacity-70">Costing margin</div>
            <div className="font-mono">{summary.margin}</div>
          </div>
        </div>
      )}

      <section className="space-y-3">
        <h3 className={`text-lg font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Operational costing grid</h3>
        <p className={`text-xs ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>
          Manual planning amounts (extension-ready for automated posting). Separate from accounting until you book expenses/invoices.
        </p>
        <div className="flex flex-wrap gap-2 items-end">
          <select
            className="border rounded-lg px-2 py-2 bg-white text-gray-900"
            value={costForm.kind}
            onChange={(e) => setCostForm((p) => ({ ...p, kind: e.target.value as ClearanceCostingKind }))}
          >
            <option value="cost">Cost</option>
            <option value="revenue">Revenue</option>
          </select>
          <Input label="" placeholder="Description" value={costForm.description} onChange={(e) => setCostForm((p) => ({ ...p, description: e.target.value }))} />
          <Input label="" placeholder="Amount" value={costForm.amount} onChange={(e) => setCostForm((p) => ({ ...p, amount: e.target.value }))} />
          <Button type="button" onClick={() => addCostLine.mutate()} disabled={addCostLine.isPending || !costForm.amount}>
            Add line
          </Button>
        </div>
        <div className={`rounded-xl border overflow-hidden ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <table className="w-full text-sm">
            <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
              <tr>
                <th className="text-left px-3 py-2">Kind</th>
                <th className="text-left px-3 py-2">Description</th>
                <th className="text-right px-3 py-2">Amount</th>
                <th className="text-right px-3 py-2">—</th>
              </tr>
            </thead>
            <tbody>
              {(costing.data?.results ?? []).map((ln) => (
                <tr key={ln.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                  <td className="px-3 py-2">{ln.kind}</td>
                  <td className="px-3 py-2">{ln.description || '—'}</td>
                  <td className="px-3 py-2 text-right font-mono">{ln.amount}</td>
                  <td className="px-3 py-2 text-right">
                    <button type="button" className="text-red-400 text-xs hover:underline" onClick={() => delCost.mutate(ln.id)}>
                      Remove
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="space-y-3">
        <h3 className={`text-lg font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Accounts profitability</h3>
        <p className={`text-xs ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>
          Posted operational documents for this job sheet (filter uses linked expense/invoice lines).
        </p>
        <JobProfitabilityCard initialJobId={s.job} initialClearanceJobSheetId={sheetId} />
      </section>

      <section className="space-y-4">
        <h3 className={`text-lg font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Goods declarations (references)</h3>
        <div className="flex flex-wrap gap-2 items-end">
          <Input label="" placeholder="GD number (manual)" value={newGd.gd_no} onChange={(e) => setNewGd((p) => ({ ...p, gd_no: e.target.value }))} />
          <Input label="" type="date" value={newGd.gd_date} onChange={(e) => setNewGd((p) => ({ ...p, gd_date: e.target.value }))} />
          <Button
            type="button"
            disabled={createGd.isPending || !newGd.gd_no.trim()}
            onClick={() => createGd.mutate()}
          >
            Add GD
          </Button>
        </div>
        {createGd.isError && <p className="text-red-500 text-xs">{formatApiError(createGd.error)}</p>}

        <div className={`rounded-xl border overflow-hidden ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <table className="w-full text-sm">
            <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
              <tr>
                <th className="text-left px-3 py-2">GD no</th>
                <th className="text-left px-3 py-2">Date</th>
                <th className="text-left px-3 py-2">Status</th>
                <th className="text-right px-3 py-2">Open</th>
              </tr>
            </thead>
            <tbody>
              {(gds.data?.results ?? []).map((g) => (
                <tr key={g.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                  <td className="px-3 py-2 font-mono">{g.gd_no}</td>
                  <td className="px-3 py-2">{g.gd_date}</td>
                  <td className="px-3 py-2">{g.status_display ?? g.status}</td>
                  <td className="px-3 py-2 text-right space-x-2">
                    <button
                      type="button"
                      className="text-emerald-400 hover:underline"
                      onClick={() => {
                        setSelectedGdId(g.id);
                        syncDutyFromGd(g);
                      }}
                    >
                      Select
                    </button>
                    <a
                      className="text-sky-400 hover:underline"
                      href={apiHref(customClearanceApi.clearanceRecordUrl(g.id, 'html'))}
                      target="_blank"
                      rel="noreferrer"
                    >
                      Print record
                    </a>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {selectedGd && (
        <section className={`space-y-4 rounded-xl border p-5 ${isDark ? 'border-gray-700 bg-gray-900/30' : 'border-gray-200'}`}>
          <h4 className={`font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>GD {selectedGd.gd_no}</h4>

          <div className="grid md:grid-cols-3 gap-3">
            <Input label="Duty amount" value={dutyForm.duty_amount} onChange={(e) => setDutyForm((p) => ({ ...p, duty_amount: e.target.value }))} />
            <Input label="Taxes" value={dutyForm.taxes_amount} onChange={(e) => setDutyForm((p) => ({ ...p, taxes_amount: e.target.value }))} />
            <Input label="Other charges" value={dutyForm.other_charges} onChange={(e) => setDutyForm((p) => ({ ...p, other_charges: e.target.value }))} />
          </div>
          <Input
            label="Authorization note (required when changing duty/tax/charges)"
            value={dutyForm.override_reason}
            onChange={(e) => setDutyForm((p) => ({ ...p, override_reason: e.target.value }))}
          />
          <Button type="button" variant="secondary" disabled={patchDuty.isPending} onClick={() => patchDuty.mutate()}>
            Save duty / tax
          </Button>
          {patchDuty.isError && <p className="text-red-500 text-xs">{formatApiError(patchDuty.error)}</p>}

          <div className="border-t border-gray-700 pt-4 space-y-2">
            <p className={`text-sm font-medium ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>Record clearance status</p>
            <p className={`text-xs ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>
              Pending → Cleared marks an internal reference only.
            </p>
            <div className="flex flex-wrap gap-2 items-end">
              <Input label="" placeholder="Clearance reference" value={clearRef} onChange={(e) => setClearRef(e.target.value)} />
              <Button type="button" disabled={recordClear.isPending || selectedGd.status === 'cleared'} onClick={() => recordClear.mutate()}>
                Mark cleared
              </Button>
            </div>
            {recordClear.isError && <p className="text-red-500 text-xs">{formatApiError(recordClear.error)}</p>}
          </div>

          <div className="border-t border-gray-700 pt-4 space-y-2">
            <p className={`text-sm font-medium ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>Challan payments</p>
            <div className="flex flex-wrap gap-2">
              <Input placeholder="Challan no" value={challanForm.challan_no} onChange={(e) => setChallanForm((p) => ({ ...p, challan_no: e.target.value }))} />
              <Input placeholder="Bank" value={challanForm.bank_name} onChange={(e) => setChallanForm((p) => ({ ...p, bank_name: e.target.value }))} />
              <Input type="date" value={challanForm.payment_date} onChange={(e) => setChallanForm((p) => ({ ...p, payment_date: e.target.value }))} />
              <Input placeholder="Amount" value={challanForm.amount} onChange={(e) => setChallanForm((p) => ({ ...p, amount: e.target.value }))} />
              <Button type="button" disabled={addChallan.isPending} onClick={() => addChallan.mutate()}>
                Add challan
              </Button>
            </div>
            <ul className="text-sm space-y-1 list-disc pl-5">
              {challansForGd.map((c) => (
                <li key={c.id}>
                  {c.challan_no} · {c.payment_date} · {c.amount} {c.bank_name ? `· ${c.bank_name}` : ''}
                </li>
              ))}
            </ul>
          </div>

          <div className="border-t border-gray-700 pt-4 space-y-2">
            <p className={`text-sm font-medium ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>HS-ready lines</p>
            <div className="flex flex-wrap gap-2">
              <Input placeholder="Description" value={hsForm.description} onChange={(e) => setHsForm((p) => ({ ...p, description: e.target.value }))} />
              <Input placeholder="HS code" value={hsForm.hs_code} onChange={(e) => setHsForm((p) => ({ ...p, hs_code: e.target.value }))} />
              <Button type="button" disabled={addHsItem.isPending} onClick={() => addHsItem.mutate()}>
                Add item
              </Button>
            </div>
            <ul className="text-sm space-y-1">
              {(selectedGd.items ?? []).map((it) => (
                <li key={it.id} className="flex justify-between gap-2">
                  <span>
                    {it.hs_code || '—'} · {it.description || 'Line'}
                  </span>
                  <button type="button" className="text-red-400 text-xs" onClick={() => delHsItem.mutate(it.id)}>
                    Remove
                  </button>
                </li>
              ))}
            </ul>
          </div>
        </section>
      )}
    </div>
  );
}
