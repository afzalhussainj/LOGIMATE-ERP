import { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { foundationApi } from '@/api/foundation';
import { warehouseApi } from '@/api/warehouse';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { WarehouseFilters } from '@/pages/modules/warehouse/WarehouseFilters';

export function WarehouseMovementsPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('warehouse.read');

  const [jobId, setJobId] = useState('');
  const [locationId, setLocationId] = useState('');
  const [itemId, setItemId] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [kind, setKind] = useState('');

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
    enabled: canRead && Boolean(jobId),
  });

  const params = useMemo(() => {
    const p: Record<string, string> = {};
    if (jobId) p.job = jobId;
    if (locationId) p.location = locationId;
    if (itemId) p.warehouse_item = itemId;
    if (dateFrom) p.date_from = dateFrom;
    if (dateTo) p.date_to = dateTo;
    if (kind) p.kind = kind;
    return p;
  }, [jobId, locationId, itemId, dateFrom, dateTo, kind]);

  const mvQ = useQuery({
    queryKey: ['warehouse', 'movements', params],
    queryFn: () => warehouseApi.listMovements(params),
    enabled: canRead,
  });

  if (!canRead) {
    return <EmptyState title="Permission denied" description="You need warehouse.read to view movements." />;
  }

  const jobs = jobsQ.data?.results ?? [];
  const locs = locQ.data?.results ?? [];
  const items = itemsQ.data?.results ?? [];
  const rows = mvQ.data?.results ?? [];

  return (
    <div className="space-y-6">
      <div>
        <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Movement history</h2>
        <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          Immutable ledger of inward, outward, transfers, adjustments, and damage/loss.
        </p>
      </div>

      <WarehouseFilters
        jobs={jobs}
        locations={locs}
        items={items.map((i) => ({ id: i.id, description: i.description }))}
        jobId={jobId}
        locationId={locationId}
        itemId={itemId}
        dateFrom={dateFrom}
        dateTo={dateTo}
        onJobChange={(v) => {
          setJobId(v);
          setItemId('');
        }}
        onLocationChange={setLocationId}
        onItemChange={setItemId}
        onDateFromChange={setDateFrom}
        onDateToChange={setDateTo}
        showItem
      />

      <label className="flex flex-col gap-1 text-xs font-medium text-gray-600 dark:text-gray-400 max-w-xs">
        Movement kind
        <select
          className="rounded-lg border border-gray-300 dark:border-gray-700 bg-white dark:bg-gray-950 px-2 py-2 text-sm"
          value={kind}
          onChange={(e) => setKind(e.target.value)}
        >
          <option value="">All kinds</option>
          <option value="inward">Inward</option>
          <option value="outward">Outward</option>
          <option value="transfer_out">Transfer out</option>
          <option value="transfer_in">Transfer in</option>
          <option value="damage_loss">Damage / loss</option>
          <option value="adjustment_up">Adjustment increase</option>
          <option value="adjustment_down">Adjustment decrease</option>
        </select>
      </label>

      {mvQ.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>}

      {!mvQ.isLoading && rows.length === 0 && (
        <EmptyState title="No movements" description="Posting warehouse documents will append rows here." />
      )}

      {rows.length > 0 && (
        <div className={`rounded-xl border overflow-x-auto ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <table className="w-full text-sm min-w-[800px]">
            <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
              <tr>
                <th className="text-left px-4 py-3">When</th>
                <th className="text-left px-4 py-3">Kind</th>
                <th className="text-right px-4 py-3">Qty</th>
                <th className="text-left px-4 py-3">From loc</th>
                <th className="text-left px-4 py-3">To loc</th>
                <th className="text-left px-4 py-3">Notes</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                  <td className="px-4 py-3 whitespace-nowrap">{new Date(row.created_at).toLocaleString()}</td>
                  <td className="px-4 py-3">{row.kind_display || row.kind}</td>
                  <td className="px-4 py-3 text-right tabular-nums">{row.quantity}</td>
                  <td className="px-4 py-3">{row.location_from ?? '—'}</td>
                  <td className="px-4 py-3">{row.location_to ?? '—'}</td>
                  <td className="px-4 py-3 max-w-xs truncate" title={row.notes}>
                    {row.notes}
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
