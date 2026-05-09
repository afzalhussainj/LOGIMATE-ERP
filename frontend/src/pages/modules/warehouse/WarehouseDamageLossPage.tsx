import { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { foundationApi } from '@/api/foundation';
import { warehouseApi } from '@/api/warehouse';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { WarehouseFilters } from '@/pages/modules/warehouse/WarehouseFilters';
import { formatApiError } from '@/utils/apiError';

export function WarehouseDamageLossPage() {
  const { isDark } = useTheme();
  const qc = useQueryClient();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('warehouse.read');
  const canWrite = isTenantOwner || permissions.includes('warehouse.write');

  const [jobId, setJobId] = useState('');
  const [itemId, setItemId] = useState('');
  const [locId, setLocId] = useState('');
  const [qty, setQty] = useState('1');
  const [kind, setKind] = useState('damage');
  const [remarks, setRemarks] = useState('');
  const [recDate, setRecDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [fltJob, setFltJob] = useState('');
  const [fltLoc, setFltLoc] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [err, setErr] = useState<string | null>(null);

  const jobsQ = useQuery({
    queryKey: ['foundation', 'jobs', 'warehouse'],
    queryFn: () => foundationApi.listJobs({ module_type: 'warehouse', page_size: 200 }),
    enabled: canRead,
  });

  const locQ = useQuery({
    queryKey: ['warehouse', 'locations'],
    queryFn: () => warehouseApi.listLocations(),
    enabled: canRead,
  });

  const itemsQ = useQuery({
    queryKey: ['warehouse', 'items', jobId],
    queryFn: () => warehouseApi.listItems({ job: Number(jobId), page_size: 500 }),
    enabled: canRead && Boolean(jobId) && canWrite,
  });

  const listParams = useMemo(() => {
    const p: Record<string, string> = {};
    if (fltJob) p.job = fltJob;
    if (fltLoc) p.location = fltLoc;
    if (dateFrom) p.date_from = dateFrom;
    if (dateTo) p.date_to = dateTo;
    return p;
  }, [fltJob, fltLoc, dateFrom, dateTo]);

  const listQ = useQuery({
    queryKey: ['warehouse', 'damage-losses', listParams],
    queryFn: () => warehouseApi.listDamageLosses(listParams),
    enabled: canRead,
  });

  const createMut = useMutation({
    mutationFn: () =>
      warehouseApi.createDamageLoss({
        job: Number(jobId),
        warehouse_item: Number(itemId),
        location: Number(locId),
        kind,
        quantity: qty,
        remarks,
        recorded_date: recDate,
      }),
    onSuccess: async () => {
      setErr(null);
      setRemarks('');
      await qc.invalidateQueries({ queryKey: ['warehouse'] });
    },
    onError: (e: unknown) => setErr(formatApiError(e)),
  });

  if (!canRead) {
    return <EmptyState title="Permission denied" description="warehouse.read required." />;
  }

  const jobs = jobsQ.data?.results ?? [];
  const locs = locQ.data?.results ?? [];
  const items = itemsQ.data?.results ?? [];
  const rows = listQ.data?.results ?? [];

  return (
    <div className="space-y-8">
      <div>
        <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Damage / loss</h2>
        <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          Records shrink available and total stock at the selected bin.
        </p>
      </div>

      {canWrite && (
        <form
          className={`rounded-xl border p-4 space-y-3 max-w-xl ${isDark ? 'border-gray-800' : 'border-gray-200'}`}
          onSubmit={(e) => {
            e.preventDefault();
            setErr(null);
            if (!jobId || !itemId || !locId) {
              setErr('Job, item, and location required.');
              return;
            }
            createMut.mutate();
          }}
        >
          <p className={`text-sm font-medium ${isDark ? 'text-gray-300' : 'text-gray-800'}`}>Record event</p>
          {err && <p className="text-red-500 text-sm">{err}</p>}
          <div className="grid grid-cols-2 gap-3">
            <label className="flex flex-col gap-1 text-xs col-span-2">
              Job
              <select
                className="rounded-lg border border-gray-300 dark:border-gray-700 bg-white dark:bg-gray-950 px-2 py-2 text-sm"
                value={jobId}
                onChange={(e) => {
                  setJobId(e.target.value);
                  setItemId('');
                }}
              >
                <option value="">Select</option>
                {jobs.map((j) => (
                  <option key={j.id} value={j.id}>
                    {j.job_no}
                  </option>
                ))}
              </select>
            </label>
            <label className="flex flex-col gap-1 text-xs col-span-2">
              Item
              <select
                className="rounded-lg border border-gray-300 dark:border-gray-700 bg-white dark:bg-gray-950 px-2 py-2 text-sm"
                value={itemId}
                onChange={(e) => setItemId(e.target.value)}
                disabled={!jobId}
              >
                <option value="">{jobId ? 'Select item' : 'Job first'}</option>
                {items.map((it) => (
                  <option key={it.id} value={it.id}>
                    #{it.sequence_no} {it.description}
                  </option>
                ))}
              </select>
            </label>
            <label className="flex flex-col gap-1 text-xs col-span-2">
              Location
              <select
                className="rounded-lg border border-gray-300 dark:border-gray-700 bg-white dark:bg-gray-950 px-2 py-2 text-sm"
                value={locId}
                onChange={(e) => setLocId(e.target.value)}
              >
                <option value="">Select</option>
                {locs.map((l) => (
                  <option key={l.id} value={l.id}>
                    {l.location_code}
                  </option>
                ))}
              </select>
            </label>
            <label className="flex flex-col gap-1 text-xs">
              Kind
              <select
                className="rounded-lg border border-gray-300 dark:border-gray-700 bg-white dark:bg-gray-950 px-2 py-2 text-sm"
                value={kind}
                onChange={(e) => setKind(e.target.value)}
              >
                <option value="damage">Damage</option>
                <option value="loss">Loss</option>
              </select>
            </label>
            <label className="flex flex-col gap-1 text-xs">
              Quantity
              <Input value={qty} onChange={(e) => setQty(e.target.value)} />
            </label>
            <label className="flex flex-col gap-1 text-xs col-span-2">
              Recorded date
              <Input type="date" value={recDate} onChange={(e) => setRecDate(e.target.value)} />
            </label>
            <label className="flex flex-col gap-1 text-xs col-span-2">
              Remarks
              <Input value={remarks} onChange={(e) => setRemarks(e.target.value)} />
            </label>
          </div>
          <Button type="submit" disabled={createMut.isPending}>
            Submit
          </Button>
        </form>
      )}

      <div className="space-y-3">
        <h3 className={`font-semibold ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>History</h3>
        <WarehouseFilters
          jobs={jobs}
          locations={locs}
          jobId={fltJob}
          locationId={fltLoc}
          dateFrom={dateFrom}
          dateTo={dateTo}
          onJobChange={setFltJob}
          onLocationChange={setFltLoc}
          onDateFromChange={setDateFrom}
          onDateToChange={setDateTo}
        />

        {rows.length === 0 && !listQ.isLoading && (
          <EmptyState title="No records" description="Damage and loss entries appear here." />
        )}

        {rows.length > 0 && (
          <div className={`rounded-xl border overflow-hidden ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
            <table className="w-full text-sm">
              <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
                <tr>
                  <th className="text-left px-4 py-3">Date</th>
                  <th className="text-left px-4 py-3">Kind</th>
                  <th className="text-right px-4 py-3">Qty</th>
                  <th className="text-left px-4 py-3">Job</th>
                  <th className="text-left px-4 py-3">Item</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                    <td className="px-4 py-3">{r.recorded_date}</td>
                    <td className="px-4 py-3">{r.kind}</td>
                    <td className="px-4 py-3 text-right">{r.quantity}</td>
                    <td className="px-4 py-3">{r.job}</td>
                    <td className="px-4 py-3">{r.warehouse_item}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
