import { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { foundationApi } from '@/api/foundation';
import { warehouseApi } from '@/api/warehouse';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { WarehouseFilters } from '@/pages/modules/warehouse/WarehouseFilters';

export function WarehouseStockPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('warehouse.read');

  const [jobId, setJobId] = useState('');
  const [locationId, setLocationId] = useState('');
  const [itemId, setItemId] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');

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
    return p;
  }, [jobId, locationId, itemId, dateFrom, dateTo]);

  const stockQ = useQuery({
    queryKey: ['warehouse', 'stock-balances', params],
    queryFn: () => warehouseApi.listStockBalances(params),
    enabled: canRead,
  });

  if (!canRead) {
    return <EmptyState title="Permission denied" description="You need warehouse.read to view stock." />;
  }

  const jobs = jobsQ.data?.results ?? [];
  const locs = locQ.data?.results ?? [];
  const items = itemsQ.data?.results ?? [];
  const rows = stockQ.data?.results ?? [];

  return (
    <div className="space-y-6">
      <div>
        <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Stock</h2>
        <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          Per job, item, and location balances (total / available / remaining).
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

      {stockQ.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>}

      {!stockQ.isLoading && rows.length === 0 && (
        <EmptyState title="No balances" description="Post an inward document to create stock at a location." />
      )}

      {rows.length > 0 && (
        <div className={`rounded-xl border overflow-x-auto ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <table className="w-full text-sm min-w-[720px]">
            <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
              <tr>
                <th className="text-left px-4 py-3">Job</th>
                <th className="text-left px-4 py-3">Item</th>
                <th className="text-left px-4 py-3">Location</th>
                <th className="text-right px-4 py-3">Total</th>
                <th className="text-right px-4 py-3">Available</th>
                <th className="text-right px-4 py-3">Remaining</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                  <td className="px-4 py-3 font-mono">{row.job_no}</td>
                  <td className="px-4 py-3">{row.item_description}</td>
                  <td className="px-4 py-3 font-mono">{row.location_code}</td>
                  <td className="px-4 py-3 text-right tabular-nums">{row.quantity_total}</td>
                  <td className="px-4 py-3 text-right tabular-nums">{row.quantity_available}</td>
                  <td className="px-4 py-3 text-right tabular-nums">{row.quantity_remaining}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
