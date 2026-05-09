import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { airImportApi } from '@/api/airImport';
import { Button } from '@/components/ui/Button';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';

export function MawbDetailPage() {
  const { id } = useParams();
  const mid = id ? Number(id) : NaN;
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('air_import.read');
  const canWrite = isTenantOwner || permissions.includes('air_import.write');
  const [showManifest, setShowManifest] = useState(false);

  const mawb = useQuery({
    queryKey: ['air-import', 'mawbs', mid],
    queryFn: () => airImportApi.getMawb(mid),
    enabled: canRead && Number.isFinite(mid),
  });

  const manifest = useQuery({
    queryKey: ['air-import', 'manifest', mid],
    queryFn: () => airImportApi.getManifest(mid),
    enabled: showManifest && Number.isFinite(mid),
  });

  const hawbs = useQuery({
    queryKey: ['air-import', 'hawbs', 'mawb', mid],
    queryFn: () => airImportApi.listHawbs({ mawb: mid, page_size: 100 }),
    enabled: canRead && Number.isFinite(mid),
  });

  if (!canRead) return <p className="text-red-500 text-sm">No access.</p>;
  if (!Number.isFinite(mid)) return <p className="text-red-500 text-sm">Invalid MAWB.</p>;

  const row = mawb.data;

  return (
    <div className="space-y-6 max-w-5xl">
      <div className="flex flex-wrap justify-between gap-3">
        <div>
          <Link to="/app/air-import/operations/mawbs" className="text-sm text-indigo-500 hover:underline">
            ← MAWBs
          </Link>
          <h2 className={`mt-2 text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
            {row?.mawb_no ?? `MAWB #${mid}`}
          </h2>
        </div>
        {canWrite && row && (
          <Link to={`/app/air-import/operations/mawbs/${mid}/edit`}>
            <Button variant="secondary">Edit</Button>
          </Link>
        )}
      </div>

      {mawb.isLoading && <p className="text-sm opacity-70">Loading…</p>}
      {mawb.isError && <p className="text-red-500 text-sm">Failed to load MAWB.</p>}

      {row && (
        <dl className={`grid sm:grid-cols-2 gap-3 text-sm ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>
          <div>
            <dt className="text-xs uppercase opacity-70">Flight</dt>
            <dd>{row.flight_no || '—'}</dd>
          </div>
          <div>
            <dt className="text-xs uppercase opacity-70">Arrival</dt>
            <dd>{row.arrival_date || '—'}</dd>
          </div>
          <div>
            <dt className="text-xs uppercase opacity-70">Route</dt>
            <dd>
              {row.origin || '—'} → {row.destination || '—'}
            </dd>
          </div>
          <div>
            <dt className="text-xs uppercase opacity-70">Totals</dt>
            <dd>
              {row.total_pieces ?? '—'} pcs · {row.total_weight ?? '—'} kg
            </dd>
          </div>
        </dl>
      )}

      <div className="flex flex-wrap gap-2">
        <Button type="button" variant="secondary" onClick={() => setShowManifest((s) => !s)}>
          {showManifest ? 'Hide cargo manifest' : 'View / print cargo manifest'}
        </Button>
        {canWrite && (
          <Link to={`/app/air-import/operations/hawbs/new?mawb=${mid}`}>
            <Button>Add HAWB</Button>
          </Link>
        )}
      </div>

      {showManifest && manifest.isFetching && <p className="text-sm opacity-70">Building manifest…</p>}
      {showManifest && manifest.data?.html && (
        <iframe title="Manifest" className="w-full min-h-[480px] rounded-lg border border-gray-700/30" srcDoc={manifest.data.html} />
      )}

      <div>
        <h3 className={`text-lg font-medium mb-3 ${isDark ? 'text-white' : 'text-gray-900'}`}>House airway bills</h3>
        {hawbs.isLoading && <p className="text-sm opacity-70">Loading HAWBs…</p>}
        {(hawbs.data?.results ?? []).length === 0 && !hawbs.isLoading && (
          <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>No HAWBs yet.</p>
        )}
        {(hawbs.data?.results ?? []).length > 0 && (
          <div className={`rounded-xl border overflow-hidden ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
            <table className="w-full text-sm">
              <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
                <tr>
                  <th className="text-left px-4 py-2">HAWB</th>
                  <th className="text-left px-4 py-2">Job</th>
                  <th className="text-left px-4 py-2">Status</th>
                  <th className="text-right px-4 py-2">Open</th>
                </tr>
              </thead>
              <tbody>
                {(hawbs.data?.results ?? []).map((h) => (
                  <tr key={h.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                    <td className="px-4 py-2 font-mono">{h.hawb_no}</td>
                    <td className="px-4 py-2">{h.job_no ?? h.job}</td>
                    <td className="px-4 py-2">{h.status_display || h.status}</td>
                    <td className="px-4 py-2 text-right">
                      <Link className="text-indigo-500 hover:underline" to={`/app/air-import/operations/hawbs/${h.id}`}>
                        View
                      </Link>
                    </td>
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
