import { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { foundationApi } from '@/api/foundation';
import { warehouseApi } from '@/api/warehouse';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { WarehouseFilters } from '@/pages/modules/warehouse/WarehouseFilters';

export function WarehouseReportsPage() {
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

  const reportParams = useMemo(() => {
    const p: Record<string, string> = {};
    if (jobId) p.job = jobId;
    if (locationId) p.location = locationId;
    if (itemId) p.warehouse_item = itemId;
    if (dateFrom) p.date_from = dateFrom;
    if (dateTo) p.date_to = dateTo;
    return p;
  }, [jobId, locationId, itemId, dateFrom, dateTo]);

  const stockRep = useQuery({
    queryKey: ['warehouse', 'reports', 'stock', reportParams],
    queryFn: () => warehouseApi.stockReport(reportParams),
    enabled: canRead,
  });

  const mvRep = useQuery({
    queryKey: ['warehouse', 'reports', 'movements', reportParams],
    queryFn: () => warehouseApi.movementReport(reportParams),
    enabled: canRead,
  });

  if (!canRead) {
    return <EmptyState title="Permission denied" description="warehouse.read required for reports." />;
  }

  const jobs = jobsQ.data?.results ?? [];
  const locs = locQ.data?.results ?? [];
  const items = itemsQ.data?.results ?? [];

  return (
    <div className="space-y-10">
      <div>
        <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Reports</h2>
        <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          Stock rollup and paginated movement extract using the same filters as operations screens.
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

      <section className="space-y-3">
        <h3 className={`text-lg font-semibold ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>Stock summary</h3>
        {stockRep.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>}
        {stockRep.data && (
          <div className={`rounded-xl border p-4 ${isDark ? 'border-gray-800 bg-gray-950/40' : 'border-gray-200 bg-gray-50'}`}>
            <p className={`text-sm ${isDark ? 'text-gray-300' : 'text-gray-700'}`}>
              Totals — total: <span className="font-mono">{stockRep.data.totals.quantity_total}</span>, available:{' '}
              <span className="font-mono">{stockRep.data.totals.quantity_available}</span>, remaining:{' '}
              <span className="font-mono">{stockRep.data.totals.quantity_remaining}</span>
            </p>
            <p className={`text-xs mt-2 ${isDark ? 'text-gray-500' : 'text-gray-500'}`}>
              {stockRep.data.balances.length} balance row(s) in scope.
            </p>
          </div>
        )}
      </section>

      <section className="space-y-3">
        <h3 className={`text-lg font-semibold ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>Movement extract</h3>
        {mvRep.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>}
        {mvRep.data && mvRep.data.results.length === 0 && (
          <EmptyState title="No movements in filter" description="" />
        )}
        {mvRep.data && mvRep.data.results.length > 0 && (
          <div className={`rounded-xl border overflow-x-auto ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
            <p className={`text-xs px-4 py-2 ${isDark ? 'text-gray-500' : 'text-gray-500'}`}>
              Showing {mvRep.data.results.length} of {mvRep.data.count}
            </p>
            <table className="w-full text-sm min-w-[640px]">
              <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
                <tr>
                  <th className="text-left px-4 py-3">When</th>
                  <th className="text-left px-4 py-3">Kind</th>
                  <th className="text-right px-4 py-3">Qty</th>
                  <th className="text-left px-4 py-3">Notes</th>
                </tr>
              </thead>
              <tbody>
                {mvRep.data.results.map((row) => (
                  <tr key={row.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                    <td className="px-4 py-3 whitespace-nowrap">{new Date(row.created_at).toLocaleString()}</td>
                    <td className="px-4 py-3">{row.kind_display || row.kind}</td>
                    <td className="px-4 py-3 text-right">{row.quantity}</td>
                    <td className="px-4 py-3 max-w-xs truncate">{row.notes}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
