import { useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { seaExportApi } from '@/api/seaExport';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { formatApiError } from '@/utils/apiError';

const FLOW = ['planned', 'stuffed', 'gate_in', 'loaded', 'shipped', 'completed'] as const;

function nextStatus(cur: string): string | null {
  const i = FLOW.indexOf(cur as (typeof FLOW)[number]);
  if (i < 0 || i >= FLOW.length - 1) return null;
  return FLOW[i + 1];
}

export function ExportContainerDetailPage() {
  const { id } = useParams();
  const pk = id ? Number(id) : NaN;
  const { isDark } = useTheme();
  const qc = useQueryClient();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('sea_export.read');
  const canWrite = isTenantOwner || permissions.includes('sea_export.write');

  const row = useQuery({
    queryKey: ['sea-export', 'container', pk],
    queryFn: () => seaExportApi.getContainer(pk),
    enabled: canRead && Number.isFinite(pk),
  });

  const trans = useMutation({
    mutationFn: (status: string) => seaExportApi.transitionContainer(pk, status),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['sea-export', 'container', pk] });
      await qc.invalidateQueries({ queryKey: ['sea-export', 'containers'] });
    },
  });

  if (!canRead) return <EmptyState title="Permission denied" description="No sea export access." />;
  if (!Number.isFinite(pk)) return <EmptyState title="Invalid container" description="Check the URL." />;

  if (row.isLoading) return <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>;
  if (row.isError || !row.data) return <p className="text-red-500 text-sm">Container not found.</p>;

  const c = row.data;
  const nxt = nextStatus(c.status);

  return (
    <div className="space-y-6">
      <div>
        <h2 className={`text-2xl font-semibold font-mono ${isDark ? 'text-white' : 'text-gray-900'}`}>{c.container_no}</h2>
        <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          Status <strong>{c.status}</strong> · HBL {c.hbl_no ?? c.hbl} · Job {c.job}
        </p>
      </div>

      {canWrite && nxt && (
        <div>
          <Button type="button" disabled={trans.isPending} onClick={() => trans.mutate(nxt)}>
            Advance to {nxt.replace(/_/g, ' ')}
          </Button>
          {trans.isError && <p className="text-red-500 text-sm mt-2">{formatApiError(trans.error)}</p>}
        </div>
      )}

      <section>
        <h3 className={`font-semibold mb-2 ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>Status timeline</h3>
        <p className={`text-sm ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>
          Planned → stuffed → gate in → loaded → shipped → completed. Server enforces single-step progression.
        </p>
      </section>
    </div>
  );
}
