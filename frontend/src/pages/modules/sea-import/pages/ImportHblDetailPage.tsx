import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { seaImportApi } from '@/api/seaImport';
import { Button } from '@/components/ui/Button';
import { JobProfitabilityCard } from '@/components/opfinance/JobProfitabilityCard';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { formatApiError } from '@/utils/apiError';

export function ImportHblDetailPage() {
  const { id } = useParams();
  const hid = id ? Number(id) : NaN;
  const { isDark } = useTheme();
  const qc = useQueryClient();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('sea_import.read');
  const canWrite = isTenantOwner || permissions.includes('sea_import.write');

  const hbl = useQuery({
    queryKey: ['sea-import', 'hbl', hid],
    queryFn: () => seaImportApi.getHbl(hid),
    enabled: canRead && Number.isFinite(hid),
  });

  const dos = useQuery({
    queryKey: ['sea-import', 'delivery-orders', 'hbl', hid],
    queryFn: () => seaImportApi.listDeliveryOrders({ hbl: hid, page_size: 50 }),
    enabled: canRead && Number.isFinite(hid),
  });

  const createDo = useMutation({
    mutationFn: () => seaImportApi.createDeliveryOrder({ hbl: hid }),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['sea-import', 'delivery-orders', 'hbl', hid] });
    },
  });

  const issueDo = useMutation({
    mutationFn: (doId: number) => seaImportApi.issueDeliveryOrder(doId),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['sea-import', 'delivery-orders', 'hbl', hid] });
    },
  });

  const printDo = useMutation({
    mutationFn: (doId: number) => seaImportApi.printDeliveryOrder(doId),
    onSuccess: (res) => {
      const w = window.open('', '_blank');
      if (w) {
        w.document.write(res.html);
        w.document.close();
      }
    },
  });

  if (!canRead) return <EmptyState title="Permission denied" description="No sea import access." />;
  if (!Number.isFinite(hid)) return <EmptyState title="Invalid HBL" description="Check the URL and try again." />;

  if (hbl.isLoading) return <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>;
  if (hbl.isError || !hbl.data) return <p className="text-red-500 text-sm">HBL not found.</p>;

  const h = hbl.data;

  const expUrl = `/app/opfinance/expenses/new?job=${h.job}&sea_import_hbl=${hid}`;
  const invUrl = `/app/opfinance/invoices/new?job=${h.job}&sea_import_hbl=${hid}`;

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap gap-3 justify-between">
        <div>
          <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>{h.hbl_no}</h2>
          <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
            Job <span className="font-mono">{h.job_no ?? h.job}</span> · MBL id {h.mbl}
          </p>
        </div>
        {canWrite && (
          <Link
            to={`/app/sea-import/operations/hbls/${hid}/edit`}
            className="inline-flex items-center justify-center rounded-lg py-3 px-8 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white font-bold text-sm"
          >
            Edit
          </Link>
        )}
      </div>

      <div className="flex flex-wrap gap-3 text-sm">
        <Link className="text-sky-600 hover:underline dark:text-sky-400" to={`/app/sea-import/operations/containers?hbl=${hid}`}>
          Containers on this HBL
        </Link>
        <Link className="text-emerald-600 hover:underline dark:text-emerald-400" to={expUrl}>
          New expense (linked)
        </Link>
        <Link className="text-emerald-600 hover:underline dark:text-emerald-400" to={invUrl}>
          New invoice (linked)
        </Link>
      </div>

      <section className="space-y-3">
        <div className="flex flex-wrap items-center gap-2 justify-between">
          <h3 className={`font-semibold ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>Delivery orders</h3>
          {canWrite && (
            <Button type="button" disabled={createDo.isPending} onClick={() => createDo.mutate()}>
              Generate draft DO
            </Button>
          )}
        </div>
        {createDo.isError && <p className="text-red-500 text-xs">{formatApiError(createDo.error)}</p>}
        <ul className="space-y-2 text-sm">
          {(dos.data?.results ?? []).length === 0 && <li className={isDark ? 'text-gray-500' : 'text-gray-600'}>None.</li>}
          {(dos.data?.results ?? []).map((d) => (
            <li key={d.id} className={`flex flex-wrap gap-2 items-center ${isDark ? 'text-gray-300' : 'text-gray-800'}`}>
              <span className="font-mono">{d.do_number}</span>
              <span className="opacity-70">{d.status}</span>
              {canWrite && d.status === 'draft' && (
                <button type="button" className="text-sky-500 hover:underline text-xs" onClick={() => issueDo.mutate(d.id)}>
                  Issue
                </button>
              )}
              <button type="button" className="text-sky-500 hover:underline text-xs" onClick={() => printDo.mutate(d.id)}>
                Print HTML
              </button>
            </li>
          ))}
        </ul>
        {issueDo.isError && <p className="text-red-500 text-xs">{formatApiError(issueDo.error)}</p>}
        {printDo.isError && <p className="text-red-500 text-xs">{formatApiError(printDo.error)}</p>}
      </section>

      <section>
        <h3 className={`font-semibold mb-2 ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>Profitability</h3>
        <JobProfitabilityCard initialJobId={h.job} initialSeaImportHblId={hid} />
      </section>
    </div>
  );
}
