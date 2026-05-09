import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery } from '@tanstack/react-query';
import { seaExportApi } from '@/api/seaExport';
import { Button } from '@/components/ui/Button';
import { JobProfitabilityCard } from '@/components/opfinance/JobProfitabilityCard';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { formatApiError } from '@/utils/apiError';

function openHtml(html: string) {
  const w = window.open('', '_blank');
  if (w) {
    w.document.write(html);
    w.document.close();
  }
}

export function ExportHblDetailPage() {
  const { id } = useParams();
  const hid = id ? Number(id) : NaN;
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('sea_export.read');
  const canWrite = isTenantOwner || permissions.includes('sea_export.write');

  const hbl = useQuery({
    queryKey: ['sea-export', 'hbl', hid],
    queryFn: () => seaExportApi.getHbl(hid),
    enabled: canRead && Number.isFinite(hid),
  });

  const doc = useMutation({
    mutationFn: () => seaExportApi.documentsShipmentDetails(hid),
    onSuccess: (d) => openHtml(d.html),
  });

  if (!canRead) return <EmptyState title="Permission denied" description="No sea export access." />;
  if (!Number.isFinite(hid)) return <EmptyState title="Invalid HBL" description="Check the URL." />;

  if (hbl.isLoading) return <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>;
  if (hbl.isError || !hbl.data) return <p className="text-red-500 text-sm">HBL not found.</p>;

  const h = hbl.data;
  const expUrl = `/app/opfinance/expenses/new?job=${h.job}&sea_export_hbl=${hid}`;
  const invUrl = `/app/opfinance/invoices/new?job=${h.job}&sea_export_hbl=${hid}`;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap gap-3 justify-between">
        <div>
          <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>{h.hbl_no}</h2>
          <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
            MBL {h.mbl_no ?? h.mbl} · Job <span className="font-mono">{h.job_no ?? h.job}</span> · CBM {h.cbm}
          </p>
        </div>
        {canWrite && (
          <Link
            to={`/app/sea-export/operations/hbls/${hid}/edit`}
            className="inline-flex items-center justify-center rounded-lg py-3 px-8 bg-gray-200 dark:bg-gray-700 font-bold text-sm"
          >
            Edit
          </Link>
        )}
      </div>

      <div className="flex flex-wrap gap-3 text-sm">
        <Link className="text-sky-600 hover:underline dark:text-sky-400" to={`/app/sea-export/operations/containers?hbl=${hid}`}>
          Containers
        </Link>
        <Link className="text-sky-600 hover:underline dark:text-sky-400" to={expUrl}>
          New expense
        </Link>
        <Link className="text-sky-600 hover:underline dark:text-sky-400" to={invUrl}>
          New invoice
        </Link>
      </div>

      {canWrite && (
        <div>
          <Button type="button" variant="secondary" disabled={doc.isPending} onClick={() => doc.mutate()}>
            Shipment details (print)
          </Button>
          {doc.isError && <p className="text-red-500 text-sm mt-2">{formatApiError(doc.error)}</p>}
        </div>
      )}

      <section>
        <h3 className={`font-semibold mb-2 ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>Profitability</h3>
        <JobProfitabilityCard initialJobId={h.job} initialSeaExportHblId={hid} />
      </section>
    </div>
  );
}
