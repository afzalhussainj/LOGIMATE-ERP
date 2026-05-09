import { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { reportingApi } from '@/api/reporting';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';

function todayISO() {
  return new Date().toISOString().slice(0, 10);
}

function monthStartISO() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-01`;
}

export function FinancialReportsPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const can = isTenantOwner || permissions.includes('reporting.read');

  const [dateFrom, setDateFrom] = useState(monthStartISO());
  const [dateTo, setDateTo] = useState(todayISO());
  const [asOf, setAsOf] = useState(todayISO());
  const [branch, setBranch] = useState('');

  const paramsBal = useMemo(() => {
    const p: Record<string, string> = { as_of: asOf };
    if (branch) p.branch = branch;
    return p;
  }, [asOf, branch]);

  const paramsPeriod = useMemo(() => {
    const p: Record<string, string> = { date_from: dateFrom, date_to: dateTo };
    if (branch) p.branch = branch;
    return p;
  }, [dateFrom, dateTo, branch]);

  const bs = useQuery({
    queryKey: ['reporting', 'bs', paramsBal],
    queryFn: () => reportingApi.balanceSheet(paramsBal),
    enabled: false,
  });
  const pl = useQuery({
    queryKey: ['reporting', 'pl', paramsPeriod],
    queryFn: () => reportingApi.profitLoss(paramsPeriod),
    enabled: false,
  });
  const cf = useQuery({
    queryKey: ['reporting', 'cf', paramsPeriod],
    queryFn: () => reportingApi.cashFlow(paramsPeriod),
    enabled: false,
  });
  const out = useQuery({
    queryKey: ['reporting', 'out', paramsBal],
    queryFn: () => reportingApi.outstanding(paramsBal),
    enabled: false,
  });
  const aging = useQuery({
    queryKey: ['reporting', 'aging', asOf],
    queryFn: () => reportingApi.aging({ as_of: asOf }),
    enabled: false,
  });
  const fx = useQuery({
    queryKey: ['reporting', 'fx', paramsPeriod],
    queryFn: () => reportingApi.exchangeGainLoss(paramsPeriod),
    enabled: false,
  });
  const budget = useQuery({
    queryKey: ['reporting', 'budget'],
    queryFn: () => reportingApi.budgetVariance(),
    enabled: false,
  });

  if (!can) return <EmptyState title="Permission denied" description="reporting.read required." />;

  return (
    <div className="space-y-10 max-w-6xl">
      <div className="flex flex-wrap gap-4 items-end">
        <label className="text-xs flex flex-col gap-1">
          Period from
          <Input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} />
        </label>
        <label className="text-xs flex flex-col gap-1">
          Period to
          <Input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
        </label>
        <label className="text-xs flex flex-col gap-1">
          As-of (BS / outstanding / aging)
          <Input type="date" value={asOf} onChange={(e) => setAsOf(e.target.value)} />
        </label>
        <label className="text-xs flex flex-col gap-1">
          Branch id
          <Input placeholder="optional" value={branch} onChange={(e) => setBranch(e.target.value)} />
        </label>
      </div>

      <ReportBlock
        title="Balance sheet (GL cumulative)"
        isDark={isDark}
        loading={bs.isFetching}
        error={bs.isError}
        onRun={() => void bs.refetch()}
        note="Ledger balances through as-of date; mapped by account report category."
      >
        <JsonTable data={bs.data} />
      </ReportBlock>

      <ReportBlock
        title="Profit & loss"
        isDark={isDark}
        loading={pl.isFetching}
        error={pl.isError}
        onRun={() => void pl.refetch()}
      >
        <JsonTable data={pl.data} />
      </ReportBlock>

      <ReportBlock
        title="Cash flow (cash / bank accounts)"
        isDark={isDark}
        loading={cf.isFetching}
        error={cf.isError}
        onRun={() => void cf.refetch()}
      >
        <JsonTable data={cf.data} />
      </ReportBlock>

      <ReportBlock
        title="Outstanding (party-linked AR/AP GL)"
        isDark={isDark}
        loading={out.isFetching}
        error={out.isError}
        onRun={() => void out.refetch()}
      >
        <JsonTable data={out.data} />
      </ReportBlock>

      <ReportBlock
        title="Aging (posted invoices by bucket)"
        isDark={isDark}
        loading={aging.isFetching}
        error={aging.isError}
        onRun={() => void aging.refetch()}
      >
        <JsonTable data={aging.data} />
      </ReportBlock>

      <ReportBlock
        title="Exchange / FX line review"
        isDark={isDark}
        loading={fx.isFetching}
        error={fx.isError}
        onRun={() => void fx.refetch()}
      >
        <JsonTable data={fx.data} />
      </ReportBlock>

      <ReportBlock
        title="Budget variance"
        isDark={isDark}
        loading={budget.isFetching}
        error={budget.isError}
        onRun={() => void budget.refetch()}
      >
        <JsonTable data={budget.data} />
      </ReportBlock>
    </div>
  );
}

function ReportBlock({
  title,
  children,
  isDark,
  loading,
  error,
  onRun,
  note,
}: {
  title: string;
  children: React.ReactNode;
  isDark: boolean;
  loading: boolean;
  error: boolean;
  onRun: () => void;
  note?: string;
}) {
  return (
    <section className={`rounded-xl border p-5 ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
      <div className="flex flex-wrap justify-between gap-3 mb-3">
        <div>
          <h2 className={`text-lg font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>{title}</h2>
          {note && <p className="text-xs text-gray-500 mt-1">{note}</p>}
        </div>
        <Button type="button" variant="secondary" onClick={onRun} isLoading={loading}>
          Run
        </Button>
      </div>
      {error && <p className="text-red-500 text-sm mb-2">Request failed (check dates / permissions).</p>}
      {children}
    </section>
  );
}

function JsonTable({ data }: { data: Record<string, unknown> | undefined }) {
  if (!data) {
    return <p className="text-sm text-gray-500">Click Run to load.</p>;
  }
  return (
    <pre className="text-xs overflow-x-auto max-h-96 p-3 rounded-lg bg-black/40 text-gray-200 whitespace-pre-wrap">
      {JSON.stringify(data, null, 2)}
    </pre>
  );
}
