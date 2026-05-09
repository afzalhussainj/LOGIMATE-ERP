import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { warehouseApi } from '@/api/warehouse';
import { Button } from '@/components/ui/Button';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { formatApiError } from '@/utils/apiError';

export function WarehouseInwardDetailPage() {
  const { id } = useParams();
  const wid = id ? Number(id) : NaN;
  const { isDark } = useTheme();
  const qc = useQueryClient();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('warehouse.read');
  const canWrite = isTenantOwner || permissions.includes('warehouse.write');

  const q = useQuery({
    queryKey: ['warehouse', 'inward', wid],
    queryFn: () => warehouseApi.getInward(wid),
    enabled: canRead && Number.isFinite(wid),
  });

  const postMut = useMutation({
    mutationFn: () => warehouseApi.postInward(wid),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['warehouse', 'inward', wid] });
      await qc.invalidateQueries({ queryKey: ['warehouse'] });
    },
  });

  if (!Number.isFinite(wid)) {
    return <p className="text-red-500 text-sm">Invalid id.</p>;
  }

  if (!canRead) {
    return <p className="text-red-500 text-sm">Permission denied.</p>;
  }

  const row = q.data;

  return (
    <div className="space-y-6 max-w-4xl">
      <Link to="/app/warehouse/inwards" className="text-sm text-indigo-500 hover:underline">
        ← Inwards
      </Link>
      <div className="flex flex-wrap justify-between gap-3">
        <div>
          <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
            {row?.inward_no ?? `Inward #${wid}`}
          </h2>
          {row && (
            <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
              Job {row.job} · {row.status_display || row.status} · {row.inward_date}
            </p>
          )}
        </div>
        {row?.status === 'draft' && canWrite && (
          <Button
            onClick={() => postMut.mutate()}
            disabled={postMut.isPending}
          >
            Post inward
          </Button>
        )}
      </div>

      {postMut.isError && <p className="text-red-500 text-sm">{formatApiError(postMut.error)}</p>}

      {q.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>}

      {row && (
        <div className={`rounded-xl border overflow-hidden ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <table className="w-full text-sm">
            <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
              <tr>
                <th className="text-left px-4 py-3">Item id</th>
                <th className="text-right px-4 py-3">Qty</th>
                <th className="text-left px-4 py-3">Location</th>
              </tr>
            </thead>
            <tbody>
              {row.lines.map((ln) => (
                <tr key={ln.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                  <td className="px-4 py-3 font-mono">{ln.warehouse_item}</td>
                  <td className="px-4 py-3 text-right">{ln.quantity}</td>
                  <td className="px-4 py-3">{ln.location}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
