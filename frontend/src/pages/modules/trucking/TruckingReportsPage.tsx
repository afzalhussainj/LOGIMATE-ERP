import { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { foundationApi } from '@/api/foundation';
import { truckingApi } from '@/api/trucking';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';

export function TruckingReportsPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('trucking.read');

  const [jobId, setJobId] = useState('');
  const [containerId, setContainerId] = useState('');
  const [driverId, setDriverId] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');

  const jobsQ = useQuery({
    queryKey: ['foundation', 'jobs', 'trucking-reports'],
    queryFn: () => foundationApi.listJobs({ module_type: 'trucking', page_size: 200 }),
    enabled: canRead,
  });

  const containersQ = useQuery({
    queryKey: ['trucking', 'containers', 'reports', jobId],
    queryFn: () => truckingApi.listContainers({ job: jobId, page_size: 500 }),
    enabled: canRead && Boolean(jobId),
  });

  const driversQ = useQuery({
    queryKey: ['trucking', 'drivers', 'reports'],
    queryFn: () => truckingApi.listDrivers({ page_size: 500 }),
    enabled: canRead,
  });

  const params = useMemo(() => {
    const p: Record<string, string> = {};
    if (jobId) p.job = jobId;
    if (containerId) p.trucking_container = containerId;
    if (driverId) p.driver = driverId;
    if (dateFrom) p.date_from = dateFrom;
    if (dateTo) p.date_to = dateTo;
    return p;
  }, [jobId, containerId, driverId, dateFrom, dateTo]);

  const reportQ = useQuery({
    queryKey: ['trucking', 'reports', 'summary', params],
    queryFn: () => truckingApi.reportSummary(params),
    enabled: canRead,
  });

  if (!canRead) return <EmptyState title="Permission denied" description="trucking.read required." />;

  const byStatus = reportQ.data?.trip_counts_by_status ?? {};
  const total = reportQ.data?.total_trips ?? 0;

  return (
    <div className="space-y-6">
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Reports</h2>
      <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
        Trip counts by status for the selected filters (planned dispatch date range).
      </p>

      <div className="flex flex-wrap gap-3 items-end">
        <label className="text-xs flex flex-col gap-1">
          Job
          <select
            className="rounded-lg border border-gray-300 dark:border-gray-700 bg-white dark:bg-gray-950 px-2 py-2 text-sm min-w-[160px]"
            value={jobId}
            onChange={(e) => {
              setJobId(e.target.value);
              setContainerId('');
            }}
          >
            <option value="">All</option>
            {(jobsQ.data?.results ?? []).map((j) => (
              <option key={j.id} value={j.id}>
                {j.job_no}
              </option>
            ))}
          </select>
        </label>
        <label className="text-xs flex flex-col gap-1">
          Container row
          <select
            className="rounded-lg border border-gray-300 dark:border-gray-700 bg-white dark:bg-gray-950 px-2 py-2 text-sm min-w-[160px]"
            value={containerId}
            onChange={(e) => setContainerId(e.target.value)}
            disabled={!jobId}
          >
            <option value="">All</option>
            {(containersQ.data?.results ?? []).map((c) => (
              <option key={c.id} value={c.id}>
                {c.container_no}
              </option>
            ))}
          </select>
        </label>
        <label className="text-xs flex flex-col gap-1">
          Driver
          <select
            className="rounded-lg border border-gray-300 dark:border-gray-700 bg-white dark:bg-gray-950 px-2 py-2 text-sm min-w-[140px]"
            value={driverId}
            onChange={(e) => setDriverId(e.target.value)}
          >
            <option value="">All</option>
            {(driversQ.data?.results ?? []).map((d) => (
              <option key={d.id} value={d.id}>
                {d.full_name}
              </option>
            ))}
          </select>
        </label>
        <label className="text-xs flex flex-col gap-1">
          From
          <input
            type="date"
            className="rounded-lg border border-gray-300 dark:border-gray-700 bg-white dark:bg-gray-950 px-2 py-2 text-sm"
            value={dateFrom}
            onChange={(e) => setDateFrom(e.target.value)}
          />
        </label>
        <label className="text-xs flex flex-col gap-1">
          To
          <input
            type="date"
            className="rounded-lg border border-gray-300 dark:border-gray-700 bg-white dark:bg-gray-950 px-2 py-2 text-sm"
            value={dateTo}
            onChange={(e) => setDateTo(e.target.value)}
          />
        </label>
      </div>

      {reportQ.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>}
      {reportQ.isError && <p className="text-red-500 text-sm">Failed to load report.</p>}

      {!reportQ.isLoading && !reportQ.isError && (
        <div className={`rounded-xl border p-6 ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <p className={`text-lg font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Total trips: {total}</p>
          <ul className="mt-4 space-y-2">
            {Object.entries(byStatus).map(([st, n]) => (
              <li key={st} className={`flex justify-between text-sm ${isDark ? 'text-gray-300' : 'text-gray-800'}`}>
                <span className="capitalize">{st.replace(/_/g, ' ')}</span>
                <span className="font-mono">{n}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
