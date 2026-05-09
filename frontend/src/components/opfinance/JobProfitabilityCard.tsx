import { useEffect, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { opfinanceApi } from '@/api/opfinance';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { useTheme } from '@/hooks/useTheme';
import { formatDecimalQuant } from '@/utils/money';
import { formatApiError } from '@/utils/apiError';

interface JobProfitabilityCardProps {
  /** When set, prefills the job filter (modules can embed this on job detail later). */
  initialJobId?: number;
  /** Prefills clearance job sheet PK filter (custom clearance expenses/invoices). */
  initialClearanceJobSheetId?: number;
  /** When set, prefills HAWB contains (air import). */
  initialHawb?: string;
  /** When set, prefills export HAWB id filter (air export). */
  initialAirExportHawbId?: number;
  /** When set, prefills Sea Import HBL id filter. */
  initialSeaImportHblId?: number;
  /** When set, prefills Sea Export HBL id filter. */
  initialSeaExportHblId?: number;
}

/** Reusable profitability summary; supply filters then Run. */
export function JobProfitabilityCard({
  initialJobId,
  initialClearanceJobSheetId,
  initialHawb,
  initialAirExportHawbId,
  initialSeaImportHblId,
  initialSeaExportHblId,
}: JobProfitabilityCardProps) {
  const { isDark } = useTheme();
  const [jobId, setJobId] = useState(initialJobId ? String(initialJobId) : '');
  const [clearanceSheetId, setClearanceSheetId] = useState(
    initialClearanceJobSheetId ? String(initialClearanceJobSheetId) : ''
  );
  const [customerId, setCustomerId] = useState('');
  const [hawb, setHawb] = useState(initialHawb ?? '');
  const [hbl, setHbl] = useState('');
  const [mawb, setMawb] = useState('');
  const [mbl, setMbl] = useState('');
  const [aeHawb, setAeHawb] = useState(initialAirExportHawbId ? String(initialAirExportHawbId) : '');
  const [siHbl, setSiHbl] = useState(initialSeaImportHblId ? String(initialSeaImportHblId) : '');
  const [sxHbl, setSxHbl] = useState(initialSeaExportHblId ? String(initialSeaExportHblId) : '');

  useEffect(() => {
    if (initialJobId) setJobId(String(initialJobId));
  }, [initialJobId]);

  useEffect(() => {
    if (initialClearanceJobSheetId) setClearanceSheetId(String(initialClearanceJobSheetId));
  }, [initialClearanceJobSheetId]);

  const q = useQuery({
    queryKey: [
      'opfinance',
      'profitability',
      jobId,
      clearanceSheetId,
      customerId,
      hawb,
      hbl,
      mawb,
      mbl,
      aeHawb,
      siHbl,
      sxHbl,
    ],
    queryFn: () =>
      opfinanceApi.profitability({
        job: jobId || undefined,
        clearance_job_sheet: clearanceSheetId || undefined,
        primary_customer: customerId || undefined,
        hawb: hawb || undefined,
        hbl: hbl || undefined,
        mawb: mawb || undefined,
        mbl: mbl || undefined,
        air_export_hawb: aeHawb || undefined,
        sea_import_hbl: siHbl || undefined,
        sea_export_hbl: sxHbl || undefined,
      }),
    enabled: false,
  });

  const d = q.data;

  return (
    <div className={`rounded-xl border p-4 space-y-4 ${isDark ? 'border-gray-800 bg-gray-950/40' : 'border-gray-200 bg-white'}`}>
      <div className="flex flex-wrap gap-3 items-end">
        <Input label="Job id" value={jobId} onChange={(e) => setJobId(e.target.value)} placeholder="optional" />
        <Input
          label="Clearance job sheet id"
          value={clearanceSheetId}
          onChange={(e) => setClearanceSheetId(e.target.value)}
          placeholder="optional"
        />
        <Input
          label="Primary customer id"
          value={customerId}
          onChange={(e) => setCustomerId(e.target.value)}
          placeholder="optional"
        />
        <Input label="HAWB contains" value={hawb} onChange={(e) => setHawb(e.target.value)} placeholder="optional" />
        <Input label="HBL contains" value={hbl} onChange={(e) => setHbl(e.target.value)} placeholder="optional" />
        <Input label="MAWB contains" value={mawb} onChange={(e) => setMawb(e.target.value)} placeholder="optional" />
        <Input label="MBL contains" value={mbl} onChange={(e) => setMbl(e.target.value)} placeholder="optional" />
        <Input
          label="Air export HAWB id"
          value={aeHawb}
          onChange={(e) => setAeHawb(e.target.value)}
          placeholder="optional PK"
        />
        <Input
          label="Sea import HBL id"
          value={siHbl}
          onChange={(e) => setSiHbl(e.target.value)}
          placeholder="optional PK"
        />
        <Input
          label="Sea export HBL id"
          value={sxHbl}
          onChange={(e) => setSxHbl(e.target.value)}
          placeholder="optional PK"
        />
        <Button type="button" onClick={() => void q.refetch()}>
          Run
        </Button>
      </div>

      {q.isFetching && <p className="text-sm opacity-70">Loading…</p>}
      {q.error && <p className="text-red-500 text-sm">{formatApiError(q.error)}</p>}

      {d && (
        <div className={`grid sm:grid-cols-2 lg:grid-cols-4 gap-3 text-sm ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>
          <div>
            <div className="text-xs uppercase opacity-70">Base currency</div>
            <div className="font-medium">{d.base_currency_code ?? '—'}</div>
          </div>
          <div>
            <div className="text-xs uppercase opacity-70">Total revenue</div>
            <div className="font-mono tabular-nums">{formatDecimalQuant(d.total_revenue)}</div>
          </div>
          <div>
            <div className="text-xs uppercase opacity-70">Total expense</div>
            <div className="font-mono tabular-nums">{formatDecimalQuant(d.total_expense)}</div>
          </div>
          <div>
            <div className="text-xs uppercase opacity-70">Gross profit</div>
            <div className="font-mono tabular-nums">{formatDecimalQuant(d.gross_profit)}</div>
          </div>
          <div className="sm:col-span-2">
            <div className="text-xs uppercase opacity-70">Profit margin</div>
            <div className="font-medium">
              {d.profit_margin_pct != null ? `${d.profit_margin_pct}%` : '—'}
            </div>
          </div>
        </div>
      )}
      {d?.detail && <p className={`text-xs ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>{d.detail}</p>}
    </div>
  );
}
