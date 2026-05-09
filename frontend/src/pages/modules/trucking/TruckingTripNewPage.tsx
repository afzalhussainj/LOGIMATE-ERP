import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { foundationApi } from '@/api/foundation';
import { truckingApi } from '@/api/trucking';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { formatApiError } from '@/utils/apiError';

export function TruckingTripNewPage() {
  const { isDark } = useTheme();
  const nav = useNavigate();
  const { permissions, isTenantOwner } = useAuth();
  const canWrite = isTenantOwner || permissions.includes('trucking.write');

  const [jobId, setJobId] = useState('');
  const containersQ = useQuery({
    queryKey: ['trucking', 'containers', jobId],
    queryFn: () => truckingApi.listContainers({ job: jobId, page_size: 500 }),
    enabled: canWrite && Boolean(jobId),
  });

  const jobsQ = useQuery({
    queryKey: ['foundation', 'jobs', 'trucking'],
    queryFn: () => foundationApi.listJobs({ module_type: 'trucking', page_size: 200 }),
    enabled: canWrite,
  });

  const partiesQ = useQuery({
    queryKey: ['foundation', 'parties', 'trucking-trip'],
    queryFn: () => foundationApi.listParties({ page_size: 500 }),
    enabled: canWrite,
  });

  const vehiclesQ = useQuery({
    queryKey: ['trucking', 'vehicles'],
    queryFn: () => truckingApi.listVehicles({ page_size: 500 }),
    enabled: canWrite,
  });

  const driversQ = useQuery({
    queryKey: ['trucking', 'drivers'],
    queryFn: () => truckingApi.listDrivers({ page_size: 500 }),
    enabled: canWrite,
  });

  const [tcId, setTcId] = useState('');
  const [custId, setCustId] = useState('');
  const [vehId, setVehId] = useState('');
  const [drvId, setDrvId] = useState('');
  const [pickup, setPickup] = useState('');
  const [delivery, setDelivery] = useState('');
  const [err, setErr] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  if (!canWrite) return <EmptyState title="Permission denied" description="trucking.write required." />;

  const jobs = jobsQ.data?.results ?? [];
  const containers = containersQ.data?.results ?? [];

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr(null);
    setLoading(true);
    try {
      const res = await truckingApi.createTrip({
        trucking_container: Number(tcId),
        customer_party: Number(custId),
        vehicle: Number(vehId),
        driver: Number(drvId),
        pickup_location: pickup,
        delivery_location: delivery,
      });
      nav(`/app/trucking/trips/${res.id}`);
    } catch (ex: unknown) {
      setErr(formatApiError(ex));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 max-w-xl">
      <Link to="/app/trucking/trips" className="text-sm text-indigo-500 hover:underline">
        ← Trips
      </Link>
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>New trip</h2>
      {err && <p className="text-red-500 text-sm">{err}</p>}
      <form className="space-y-4" onSubmit={onSubmit}>
        <label className="flex flex-col gap-1 text-sm">
          Job (filters containers)
          <select
            required
            className="rounded-lg border border-gray-300 dark:border-gray-700 bg-white dark:bg-gray-950 px-2 py-2"
            value={jobId}
            onChange={(e) => {
              setJobId(e.target.value);
              setTcId('');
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
          Container row *
          <select
            required
            className="rounded-lg border border-gray-300 dark:border-gray-700 bg-white dark:bg-gray-950 px-2 py-2"
            value={tcId}
            onChange={(e) => setTcId(e.target.value)}
            disabled={!jobId}
          >
            <option value="">{jobId ? 'Select container' : 'Choose job first'}</option>
            {containers.map((c) => (
              <option key={c.id} value={c.id}>
                {c.container_no}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-sm">
          Customer (must match job primary) *
          <select
            required
            className="rounded-lg border border-gray-300 dark:border-gray-700 bg-white dark:bg-gray-950 px-2 py-2"
            value={custId}
            onChange={(e) => setCustId(e.target.value)}
          >
            <option value="">Select party</option>
            {(partiesQ.data?.results ?? []).map((p) => (
              <option key={p.id} value={p.id}>
                {p.display_name}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-sm">
          Vehicle *
          <select
            required
            className="rounded-lg border border-gray-300 dark:border-gray-700 bg-white dark:bg-gray-950 px-2 py-2"
            value={vehId}
            onChange={(e) => setVehId(e.target.value)}
          >
            <option value="">Select</option>
            {(vehiclesQ.data?.results ?? []).map((v) => (
              <option key={v.id} value={v.id}>
                {v.truck_no}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-sm">
          Driver *
          <select
            required
            className="rounded-lg border border-gray-300 dark:border-gray-700 bg-white dark:bg-gray-950 px-2 py-2"
            value={drvId}
            onChange={(e) => setDrvId(e.target.value)}
          >
            <option value="">Select</option>
            {(driversQ.data?.results ?? []).map((d) => (
              <option key={d.id} value={d.id}>
                {d.full_name}
              </option>
            ))}
          </select>
        </label>
        <Input placeholder="Pickup location *" value={pickup} onChange={(e) => setPickup(e.target.value)} required />
        <Input placeholder="Delivery location *" value={delivery} onChange={(e) => setDelivery(e.target.value)} required />
        <Button type="submit" disabled={loading}>
          Create trip
        </Button>
      </form>
    </div>
  );
}
