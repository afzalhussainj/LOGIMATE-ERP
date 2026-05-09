import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useMutation, useQuery } from '@tanstack/react-query';
import { foundationApi } from '@/api/foundation';
import { warehouseApi } from '@/api/warehouse';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { formatApiError } from '@/utils/apiError';

export function WarehouseOutwardNewPage() {
  const { isDark } = useTheme();
  const navigate = useNavigate();
  const { permissions, isTenantOwner } = useAuth();
  const canWrite = isTenantOwner || permissions.includes('warehouse.write');

  const jobsQ = useQuery({
    queryKey: ['foundation', 'jobs', 'warehouse'],
    queryFn: () => foundationApi.listJobs({ module_type: 'warehouse', page_size: 200 }),
    enabled: canWrite,
  });

  const locQ = useQuery({
    queryKey: ['warehouse', 'locations'],
    queryFn: () => warehouseApi.listLocations(),
    enabled: canWrite,
  });

  const [jobId, setJobId] = useState('');
  const itemsQ = useQuery({
    queryKey: ['warehouse', 'items', jobId],
    queryFn: () => warehouseApi.listItems({ job: Number(jobId), page_size: 500 }),
    enabled: canWrite && Boolean(jobId),
  });

  const [outwardDate, setOutwardDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [itemId, setItemId] = useState('');
  const [locId, setLocId] = useState('');
  const [qty, setQty] = useState('1');
  const [err, setErr] = useState<string | null>(null);

  const createMut = useMutation({
    mutationFn: () =>
      warehouseApi.createOutward({
        job: Number(jobId),
        outward_date: outwardDate,
        lines: [{ warehouse_item: Number(itemId), location: Number(locId), quantity: qty }],
      }),
    onSuccess: (data) => navigate(`/app/warehouse/outwards/${data.id}`),
    onError: (e: unknown) => setErr(formatApiError(e)),
  });

  if (!canWrite) {
    return <EmptyState title="Permission denied" description="warehouse.write is required." />;
  }

  const jobs = jobsQ.data?.results ?? [];
  const locs = locQ.data?.results ?? [];
  const items = itemsQ.data?.results ?? [];

  return (
    <div className="space-y-6 max-w-xl">
      <Link to="/app/warehouse/outwards" className="text-sm text-indigo-500 hover:underline">
        ← Outwards
      </Link>
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>New outward</h2>

      {err && <p className="text-red-500 text-sm">{err}</p>}

      <form
        className="space-y-4"
        onSubmit={(e) => {
          e.preventDefault();
          setErr(null);
          if (!jobId || !itemId || !locId) {
            setErr('Job, item, and location are required.');
            return;
          }
          createMut.mutate();
        }}
      >
        <label className="flex flex-col gap-1 text-sm">
          <span className={isDark ? 'text-gray-300' : 'text-gray-700'}>Job</span>
          <select
            required
            className="rounded-lg border border-gray-300 dark:border-gray-700 bg-white dark:bg-gray-950 px-2 py-2"
            value={jobId}
            onChange={(e) => {
              setJobId(e.target.value);
              setItemId('');
            }}
          >
            <option value="">Select job</option>
            {jobs.map((j) => (
              <option key={j.id} value={j.id}>
                {j.job_no}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-sm">
          <span className={isDark ? 'text-gray-300' : 'text-gray-700'}>Outward date</span>
          <Input type="date" value={outwardDate} onChange={(e) => setOutwardDate(e.target.value)} required />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          <span className={isDark ? 'text-gray-300' : 'text-gray-700'}>Warehouse item</span>
          <select
            required
            className="rounded-lg border border-gray-300 dark:border-gray-700 bg-white dark:bg-gray-950 px-2 py-2"
            value={itemId}
            onChange={(e) => setItemId(e.target.value)}
            disabled={!jobId}
          >
            <option value="">{jobId ? 'Select item' : 'Select job first'}</option>
            {items.map((it) => (
              <option key={it.id} value={it.id}>
                #{it.sequence_no} {it.description}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-sm">
          <span className={isDark ? 'text-gray-300' : 'text-gray-700'}>Pick from location</span>
          <select
            required
            className="rounded-lg border border-gray-300 dark:border-gray-700 bg-white dark:bg-gray-950 px-2 py-2"
            value={locId}
            onChange={(e) => setLocId(e.target.value)}
          >
            <option value="">Select location</option>
            {locs.map((l) => (
              <option key={l.id} value={l.id}>
                {l.location_code}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-sm">
          <span className={isDark ? 'text-gray-300' : 'text-gray-700'}>Quantity to release</span>
          <Input value={qty} onChange={(e) => setQty(e.target.value)} required />
        </label>
        <Button type="submit" disabled={createMut.isPending}>
          Save draft
        </Button>
      </form>
    </div>
  );
}
