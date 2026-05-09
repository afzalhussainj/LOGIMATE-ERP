import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { seaImportApi } from '@/api/seaImport';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { formatApiError } from '@/utils/apiError';

export function ImportBookingDetailPage() {
  const { id } = useParams();
  const pk = id ? Number(id) : NaN;
  const { isDark } = useTheme();
  const qc = useQueryClient();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('sea_import.read');
  const canWrite = isTenantOwner || permissions.includes('sea_import.write');

  const booking = useQuery({
    queryKey: ['sea-import', 'booking', pk],
    queryFn: () => seaImportApi.getBooking(pk),
    enabled: canRead && Number.isFinite(pk),
  });

  const advance = useMutation({
    mutationFn: () => seaImportApi.advanceBookingWorkflow(pk),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['sea-import', 'booking', pk] });
    },
  });

  if (!canRead) return <EmptyState title="Permission denied" description="No sea import access." />;
  if (!Number.isFinite(pk)) return <EmptyState title="Invalid booking" description="Check the URL and try again." />;

  if (booking.isLoading) return <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>;
  if (booking.isError || !booking.data) return <p className="text-red-500 text-sm">Booking not found.</p>;

  const b = booking.data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap gap-3 justify-between items-start">
        <div>
          <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>{b.booking_no}</h2>
          <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
            Job <span className="font-mono">{b.job_no ?? b.job}</span> · Stage <strong>{b.workflow_stage}</strong>
          </p>
        </div>
        <div className="flex gap-2 flex-wrap">
          {canWrite && (
            <>
              <Link
                to={`/app/sea-import/operations/bookings/${pk}/edit`}
                className="inline-flex items-center justify-center rounded-lg py-3 px-8 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white font-bold text-sm"
              >
                Edit
              </Link>
              <Button type="button" disabled={advance.isPending} onClick={() => advance.mutate()}>
                Advance workflow
              </Button>
            </>
          )}
        </div>
      </div>

      {advance.isError && <p className="text-red-500 text-sm">{formatApiError(advance.error)}</p>}

      <div className={`rounded-xl border p-4 space-y-2 text-sm ${isDark ? 'border-gray-700' : 'border-gray-200'}`}>
        <div>
          <span className="opacity-70">Booking date:</span> {b.booking_date}
        </div>
        <div>
          <span className="opacity-70">Customer party id:</span> {b.customer}
        </div>
      </div>

      <div className="flex gap-4 text-sm">
        <Link className="text-sky-600 hover:underline dark:text-sky-400" to={`/app/sea-import/operations/mbls?booking=${pk}`}>
          View MBL for booking
        </Link>
        <Link className="text-sky-600 hover:underline dark:text-sky-400" to={`/app/foundation/jobs/${b.job}`}>
          Open foundation job
        </Link>
      </div>
    </div>
  );
}
