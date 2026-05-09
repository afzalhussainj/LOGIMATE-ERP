import { useState } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import { Link, useNavigate } from 'react-router-dom';
import { foundationApi } from '@/api/foundation';
import { warehouseApi } from '@/api/warehouse';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { formatApiError } from '@/utils/apiError';

export function WarehouseInwardNewPage() {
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
  const [billRef, setBillRef] = useState('');
  const [inwardDate, setInwardDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [desc, setDesc] = useState('');
  const [qty, setQty] = useState('1');
  const [locId, setLocId] = useState('');
  const [err, setErr] = useState<string | null>(null);

  const createMut = useMutation({
    mutationFn: () =>
      warehouseApi.createInward({
        job: Number(jobId),
        bill_reference: billRef,
        inward_date: inwardDate,
        lines: [
          {
            description_create: desc.trim(),
            quantity: qty,
            location: Number(locId),
          },
        ],
      }),
    onSuccess: (data) => navigate(`/app/warehouse/inwards/${data.id}`),
    onError: (e: unknown) => setErr(formatApiError(e)),
  });

  if (!canWrite) {
    return <EmptyState title="Permission denied" description="warehouse.write is required." />;
  }

  const jobs = jobsQ.data?.results ?? [];
  const locs = locQ.data?.results ?? [];

  return (
    <div className="space-y-6 max-w-xl">
      <Link to="/app/warehouse/inwards" className="text-sm text-indigo-500 hover:underline">
        ← Inwards
      </Link>
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>New inward</h2>

      {err && <p className="text-red-500 text-sm">{err}</p>}

      <form
        className="space-y-4"
        onSubmit={(e) => {
          e.preventDefault();
          setErr(null);
          if (!jobId || !locId || !desc.trim()) {
            setErr('Job, description, and location are required.');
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
            onChange={(e) => setJobId(e.target.value)}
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
          <span className={isDark ? 'text-gray-300' : 'text-gray-700'}>HBL / BL / AWB ref</span>
          <Input value={billRef} onChange={(e) => setBillRef(e.target.value)} placeholder="Optional" />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          <span className={isDark ? 'text-gray-300' : 'text-gray-700'}>Inward date</span>
          <Input type="date" value={inwardDate} onChange={(e) => setInwardDate(e.target.value)} required />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          <span className={isDark ? 'text-gray-300' : 'text-gray-700'}>Item description (new line)</span>
          <Input value={desc} onChange={(e) => setDesc(e.target.value)} required placeholder="Cargo / SKU description" />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          <span className={isDark ? 'text-gray-300' : 'text-gray-700'}>Quantity</span>
          <Input value={qty} onChange={(e) => setQty(e.target.value)} required />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          <span className={isDark ? 'text-gray-300' : 'text-gray-700'}>Put-away location</span>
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
        <Button type="submit" disabled={createMut.isPending}>
          Save draft
        </Button>
      </form>
    </div>
  );
}
