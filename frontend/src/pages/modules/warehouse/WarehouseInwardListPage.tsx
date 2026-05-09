import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { foundationApi } from '@/api/foundation';
import { warehouseApi } from '@/api/warehouse';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { WarehouseFilters } from '@/pages/modules/warehouse/WarehouseFilters';

export function WarehouseInwardListPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('warehouse.read');
  const canWrite = isTenantOwner || permissions.includes('warehouse.write');

  const [jobId, setJobId] = useState('');
  const [locationId, setLocationId] = useState('');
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

  const params = useMemo(() => {
    const p: Record<string, string> = {};
    if (jobId) p.job = jobId;
    if (locationId) p.location = locationId;
    if (dateFrom) p.date_from = dateFrom;
    if (dateTo) p.date_to = dateTo;
    return p;
  }, [jobId, locationId, dateFrom, dateTo]);

  const q = useQuery({
    queryKey: ['warehouse', 'inwards', params],
    queryFn: () => warehouseApi.listInwards(params),
    enabled: canRead,
  });

  if (!canRead) {
    return <EmptyState title="Permission denied" description="You need warehouse.read to view inwards." />;
  }

  const jobs = jobsQ.data?.results ?? [];
  const locs = locQ.data?.results ?? [];
  const rows = q.data?.results ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap gap-4 justify-between items-start">
        <div>
          <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Inward</h2>
          <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
            Draft ASN / inward notes; post to increase stock at locations.
          </p>
        </div>
        {canWrite && (
          <Link to="/app/warehouse/inwards/new">
            <Button>New inward</Button>
          </Link>
        )}
      </div>

      <WarehouseFilters
        jobs={jobs}
        locations={locs}
        jobId={jobId}
        locationId={locationId}
        dateFrom={dateFrom}
        dateTo={dateTo}
        onJobChange={setJobId}
        onLocationChange={setLocationId}
        onDateFromChange={setDateFrom}
        onDateToChange={setDateTo}
      />

      {q.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>}

      {!q.isLoading && rows.length === 0 && (
        <EmptyState title="No inward documents" description={canWrite ? 'Create a draft inward with lines, then post.' : ''} />
      )}

      {rows.length > 0 && (
        <div className={`rounded-xl border overflow-hidden ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <table className="w-full text-sm">
            <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
              <tr>
                <th className="text-left px-4 py-3">Inward no</th>
                <th className="text-left px-4 py-3">Date</th>
                <th className="text-left px-4 py-3">Job</th>
                <th className="text-left px-4 py-3">BL / ref</th>
                <th className="text-left px-4 py-3">Status</th>
                <th className="text-right px-4 py-3"> </th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                  <td className="px-4 py-3 font-mono">{row.inward_no}</td>
                  <td className="px-4 py-3">{row.inward_date}</td>
                  <td className="px-4 py-3">{row.job}</td>
                  <td className="px-4 py-3">{row.bill_reference || '—'}</td>
                  <td className="px-4 py-3">{row.status_display || row.status}</td>
                  <td className="px-4 py-3 text-right">
                    <Link to={`/app/warehouse/inwards/${row.id}`} className="text-indigo-500 hover:underline">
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
