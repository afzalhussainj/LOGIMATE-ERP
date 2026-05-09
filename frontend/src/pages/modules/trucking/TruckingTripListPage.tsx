import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { foundationApi } from '@/api/foundation';
import { truckingApi } from '@/api/trucking';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';

export function TruckingTripListPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('trucking.read');
  const canWrite = isTenantOwner || permissions.includes('trucking.write');

  const [jobId, setJobId] = useState('');
  const [containerId, setContainerId] = useState('');
  const [driverId, setDriverId] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');

  const driversQ = useQuery({
    queryKey: ['trucking', 'drivers'],
    queryFn: () => truckingApi.listDrivers({ page_size: 500 }),
    enabled: canRead,
  });

  const jobsQ = useQuery({
    queryKey: ['foundation', 'jobs', 'trucking'],
    queryFn: () => foundationApi.listJobs({ module_type: 'trucking', page_size: 200 }),
    enabled: canRead,
  });

  const containersQ = useQuery({
    queryKey: ['trucking', 'containers', 'trip-list', jobId],
    queryFn: () => truckingApi.listContainers({ job: jobId, page_size: 500 }),
    enabled: canRead && Boolean(jobId),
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

  const q = useQuery({
    queryKey: ['trucking', 'trips', params],
    queryFn: () => truckingApi.listTrips(params),
    enabled: canRead,
  });

  if (!canRead) return <EmptyState title="Permission denied" description="trucking.read required." />;

  const rows = q.data?.results ?? [];
  const drivers = driversQ.data?.results ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap justify-between gap-4">
        <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Trips</h2>
        {canWrite && (
          <Link to="/app/trucking/trips/new">
            <Button>New trip</Button>
          </Link>
        )}
      </div>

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
            {drivers.map((d) => (
              <option key={d.id} value={d.id}>
                {d.full_name}
              </option>
            ))}
          </select>
        </label>
        <label className="text-xs flex flex-col gap-1">
          From
          <Input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} />
        </label>
        <label className="text-xs flex flex-col gap-1">
          To
          <Input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
        </label>
      </div>

      {rows.length === 0 && !q.isLoading && <EmptyState title="No trips" description="" />}
      {rows.length > 0 && (
        <div className={`rounded-xl border overflow-x-auto ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <table className="w-full text-sm min-w-[720px]">
            <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
              <tr>
                <th className="text-left px-4 py-3">Trip no</th>
                <th className="text-left px-4 py-3">Job</th>
                <th className="text-left px-4 py-3">Container</th>
                <th className="text-left px-4 py-3">Status</th>
                <th className="text-right px-4 py-3"> </th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                  <td className="px-4 py-3 font-mono">{r.trip_no}</td>
                  <td className="px-4 py-3">{r.job_no}</td>
                  <td className="px-4 py-3 font-mono">{r.container_no}</td>
                  <td className="px-4 py-3">{r.status_display || r.status}</td>
                  <td className="px-4 py-3 text-right">
                    <Link to={`/app/trucking/trips/${r.id}`} className="text-indigo-500 hover:underline">
                      Open
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
