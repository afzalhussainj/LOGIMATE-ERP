import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { reportingApi } from '@/api/reporting';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';

export function OperationalReportsPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const can = isTenantOwner || permissions.includes('reporting.read');

  const [df, setDf] = useState('');
  const [dt, setDt] = useState('');
  const [moduleType, setModuleType] = useState('');

  const jobs = useQuery({
    queryKey: ['reporting', 'op', 'jobs', df, dt, moduleType],
    queryFn: () =>
      reportingApi.jobStatus({
        ...(df ? { date_from: df } : {}),
        ...(dt ? { date_to: dt } : {}),
        ...(moduleType ? { module: moduleType } : {}),
      }),
    enabled: false,
  });
  const inv = useQuery({
    queryKey: ['reporting', 'op', 'inv', df, dt],
    queryFn: () =>
      reportingApi.invoiceHistory({
        ...(df ? { date_from: df } : {}),
        ...(dt ? { date_to: dt } : {}),
      }),
    enabled: false,
  });
  const ship = useQuery({
    queryKey: ['reporting', 'op', 'ship'],
    queryFn: () => reportingApi.shipments(),
    enabled: false,
  });
  const cont = useQuery({
    queryKey: ['reporting', 'op', 'cont', df, dt],
    queryFn: () =>
      reportingApi.containers({
        ...(df ? { date_from: df } : {}),
        ...(dt ? { date_to: dt } : {}),
      }),
    enabled: false,
  });
  const trk = useQuery({
    queryKey: ['reporting', 'op', 'trk', df, dt],
    queryFn: () =>
      reportingApi.trucking({
        ...(df ? { date_from: df } : {}),
        ...(dt ? { date_to: dt } : {}),
      }),
    enabled: false,
  });
  const wh = useQuery({
    queryKey: ['reporting', 'op', 'wh'],
    queryFn: () => reportingApi.warehouse(),
    enabled: false,
  });

  if (!can) return <EmptyState title="Permission denied" description="reporting.read required." />;

  return (
    <div className="space-y-8 max-w-6xl">
      <div className="flex flex-wrap gap-4 items-end">
        <label className="text-xs flex flex-col gap-1">
          From
          <Input type="date" value={df} onChange={(e) => setDf(e.target.value)} />
        </label>
        <label className="text-xs flex flex-col gap-1">
          To
          <Input type="date" value={dt} onChange={(e) => setDt(e.target.value)} />
        </label>
        <label className="text-xs flex flex-col gap-1">
          Module (job status)
          <Input placeholder="e.g. trucking" value={moduleType} onChange={(e) => setModuleType(e.target.value)} />
        </label>
      </div>

      <OpBlock title="Job status" isDark={isDark} loading={jobs.isFetching} onRun={() => void jobs.refetch()}>
        <pre className="text-xs overflow-x-auto max-h-80 p-3 rounded-lg bg-black/40 text-gray-200">
          {jobs.data ? JSON.stringify(jobs.data, null, 2) : '—'}
        </pre>
      </OpBlock>

      <OpBlock title="Invoice history (recent 500)" isDark={isDark} loading={inv.isFetching} onRun={() => void inv.refetch()}>
        <pre className="text-xs overflow-x-auto max-h-80 p-3 rounded-lg bg-black/40 text-gray-200">
          {inv.data ? JSON.stringify(inv.data, null, 2) : '—'}
        </pre>
      </OpBlock>

      <OpBlock title="Shipment status (air import)" isDark={isDark} loading={ship.isFetching} onRun={() => void ship.refetch()}>
        <pre className="text-xs overflow-x-auto max-h-80 p-3 rounded-lg bg-black/40 text-gray-200">
          {ship.data ? JSON.stringify(ship.data, null, 2) : '—'}
        </pre>
      </OpBlock>

      <OpBlock title="Containers" isDark={isDark} loading={cont.isFetching} onRun={() => void cont.refetch()}>
        <pre className="text-xs overflow-x-auto max-h-80 p-3 rounded-lg bg-black/40 text-gray-200">
          {cont.data ? JSON.stringify(cont.data, null, 2) : '—'}
        </pre>
      </OpBlock>

      <OpBlock title="Trucking trips" isDark={isDark} loading={trk.isFetching} onRun={() => void trk.refetch()}>
        <pre className="text-xs overflow-x-auto max-h-80 p-3 rounded-lg bg-black/40 text-gray-200">
          {trk.data ? JSON.stringify(trk.data, null, 2) : '—'}
        </pre>
      </OpBlock>

      <OpBlock title="Warehouse" isDark={isDark} loading={wh.isFetching} onRun={() => void wh.refetch()}>
        <pre className="text-xs overflow-x-auto max-h-80 p-3 rounded-lg bg-black/40 text-gray-200">
          {wh.data ? JSON.stringify(wh.data, null, 2) : '—'}
        </pre>
      </OpBlock>
    </div>
  );
}

function OpBlock({
  title,
  children,
  isDark,
  loading,
  onRun,
}: {
  title: string;
  children: React.ReactNode;
  isDark: boolean;
  loading: boolean;
  onRun: () => void;
}) {
  return (
    <section className={`rounded-xl border p-5 ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
      <div className="flex justify-between items-center mb-3">
        <h2 className={`text-lg font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>{title}</h2>
        <Button type="button" variant="secondary" onClick={onRun} isLoading={loading}>
          Run
        </Button>
      </div>
      {children}
    </section>
  );
}
