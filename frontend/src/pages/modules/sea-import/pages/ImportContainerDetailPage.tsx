import { useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { seaImportApi } from '@/api/seaImport';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { formatApiError } from '@/utils/apiError';

const FLOW = [
  'collected',
  'loaded_shipper',
  'loaded_vessel',
  'arrived',
  'discharged',
  'cleared',
  'sent_consignee',
  'empty_returned',
] as const;

function nextStatus(cur: string): string | null {
  const i = FLOW.indexOf(cur as (typeof FLOW)[number]);
  if (i < 0 || i >= FLOW.length - 1) return null;
  return FLOW[i + 1];
}

export function ImportContainerDetailPage() {
  const { id } = useParams();
  const pk = id ? Number(id) : NaN;
  const { isDark } = useTheme();
  const qc = useQueryClient();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('sea_import.read');
  const canWrite = isTenantOwner || permissions.includes('sea_import.write');

  const row = useQuery({
    queryKey: ['sea-import', 'container', pk],
    queryFn: () => seaImportApi.getContainer(pk),
    enabled: canRead && Number.isFinite(pk),
  });

  const hist = useQuery({
    queryKey: ['sea-import', 'container-history', pk],
    queryFn: () => seaImportApi.containerStatusHistory(pk),
    enabled: canRead && Number.isFinite(pk),
  });

  const trans = useMutation({
    mutationFn: (status: string) => seaImportApi.transitionContainer(pk, status),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['sea-import', 'container', pk] });
      await qc.invalidateQueries({ queryKey: ['sea-import', 'container-history', pk] });
      await qc.invalidateQueries({ queryKey: ['sea-import', 'containers'] });
    },
  });

  if (!canRead) return <EmptyState title="Permission denied" description="No sea import access." />;
  if (!Number.isFinite(pk)) return <EmptyState title="Invalid container" description="Check the URL and try again." />;

  if (row.isLoading) return <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>;
  if (row.isError || !row.data) return <p className="text-red-500 text-sm">Container not found.</p>;

  const c = row.data;
  const nxt = nextStatus(c.status);

  return (
    <div className="space-y-6">
      <div>
        <h2 className={`text-2xl font-semibold font-mono ${isDark ? 'text-white' : 'text-gray-900'}`}>{c.container_no}</h2>
        <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          Status <strong>{c.status}</strong> · HBL {c.hbl} · Job {c.job}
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
        <ul className="space-y-2 text-sm">
          {(hist.data ?? []).length === 0 && <li className={isDark ? 'text-gray-500' : 'text-gray-600'}>No transitions logged.</li>}
          {(hist.data ?? []).map((h) => (
            <li key={h.id} className={isDark ? 'text-gray-300' : 'text-gray-700'}>
              <span className="opacity-70">{new Date(h.created_at).toLocaleString()}</span> · {h.from_status} → {h.to_status}
              {h.note ? ` · ${h.note}` : ''}
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
