import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { seaExportApi } from '@/api/seaExport';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { formatApiError } from '@/utils/apiError';

const BOOKING_FLOW = ['booking_created', 'container_stuffed', 'gate_in', 'loaded', 'shipped', 'completed'] as const;

function openHtml(html: string) {
  const w = window.open('', '_blank');
  if (w) {
    w.document.write(html);
    w.document.close();
  }
}

export function ExportBookingDetailPage() {
  const { id } = useParams();
  const pk = id ? Number(id) : NaN;
  const { isDark } = useTheme();
  const qc = useQueryClient();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('sea_export.read');
  const canWrite = isTenantOwner || permissions.includes('sea_export.write');

  const booking = useQuery({
    queryKey: ['sea-export', 'booking', pk],
    queryFn: () => seaExportApi.getBooking(pk),
    enabled: canRead && Number.isFinite(pk),
  });

  const transition = useMutation({
    mutationFn: (status: string) => seaExportApi.transitionBooking(pk, status),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['sea-export', 'booking', pk] });
    },
  });

  const printBc = useMutation({
    mutationFn: () => seaExportApi.documentsBookingConfirmation(pk),
    onSuccess: (d) => openHtml(d.html),
  });

  if (!canRead) return <EmptyState title="Permission denied" description="No sea export access." />;
  if (!Number.isFinite(pk)) return <EmptyState title="Invalid booking" description="Check the URL and try again." />;

  if (booking.isLoading) return <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>;
  if (booking.isError || !booking.data) return <p className="text-red-500 text-sm">Booking not found.</p>;

  const b = booking.data;
  const idx = BOOKING_FLOW.indexOf(b.status as (typeof BOOKING_FLOW)[number]);
  const nextStatus = idx >= 0 && idx < BOOKING_FLOW.length - 1 ? BOOKING_FLOW[idx + 1] : null;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap gap-3 justify-between items-start">
        <div>
          <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>{b.booking_no}</h2>
          <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
            Job <span className="font-mono">{b.job_no ?? b.job}</span> · Status <strong>{b.status}</strong>
          </p>
        </div>
        <div className="flex gap-2 flex-wrap">
          {canWrite && (
            <>
              <Link
                to={`/app/sea-export/operations/bookings/${pk}/edit`}
                className="inline-flex items-center justify-center rounded-lg py-3 px-8 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white font-bold text-sm"
              >
                Edit
              </Link>
              {nextStatus && (
                <Button type="button" disabled={transition.isPending} onClick={() => transition.mutate(nextStatus)}>
                  Next: {nextStatus.replace(/_/g, ' ')}
                </Button>
              )}
              <Button type="button" variant="secondary" disabled={printBc.isPending} onClick={() => printBc.mutate()}>
                Booking confirmation
              </Button>
            </>
          )}
        </div>
      </div>

      {transition.isError && <p className="text-red-500 text-sm">{formatApiError(transition.error)}</p>}
      {printBc.isError && <p className="text-red-500 text-sm">{formatApiError(printBc.error)}</p>}

      <div className={`rounded-xl border p-4 space-y-2 text-sm ${isDark ? 'border-gray-700' : 'border-gray-200'}`}>
        <div>
          <span className="opacity-70">Booking date:</span> {b.booking_date}
        </div>
        <div>
          <span className="opacity-70">POL / POD:</span> {b.pol} / {b.pod}
        </div>
        <div>
          <span className="opacity-70">Freight / service / incoterms:</span> {b.freight_type} · {b.service_type} · {b.incoterms}
        </div>
      </div>

      <div className="flex gap-4 text-sm flex-wrap">
        <Link className="text-sky-600 hover:underline dark:text-sky-400" to={`/app/sea-export/operations/mbls?booking=${pk}`}>
          View MBLs for booking
        </Link>
        <Link className="text-sky-600 hover:underline dark:text-sky-400" to={`/app/foundation/jobs/${b.job}`}>
          Open foundation job
        </Link>
      </div>
    </div>
  );
}
