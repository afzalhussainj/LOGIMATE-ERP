import { useEffect, useMemo } from 'react';
import { useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { seaExportApi } from '@/api/seaExport';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { useTheme } from '@/hooks/useTheme';
import { formatApiError } from '@/utils/apiError';
import { useOperationalLookups } from '@/pages/opfinance/useOperationalLookups';

export function ExportMblFormPage() {
  const { isDark } = useTheme();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const { id } = useParams();
  const [sp] = useSearchParams();
  const editId = id && id !== 'new' ? Number(id) : null;
  const lookups = useOperationalLookups();

  const bookings = useQuery({
    queryKey: ['sea-export', 'bookings', 'all'],
    queryFn: () => seaExportApi.listBookings({ page_size: 200 }),
    enabled: editId == null,
  });

  const vessels = useQuery({
    queryKey: ['sea-export', 'vessels'],
    queryFn: () => seaExportApi.listVessels({ page_size: 200 }),
  });

  const existing = useQuery({
    queryKey: ['sea-export', 'mbl', editId],
    queryFn: () => seaExportApi.getMbl(editId!),
    enabled: editId != null && Number.isFinite(editId),
  });

  const { register, handleSubmit, reset, watch } = useForm({
    defaultValues: {
      booking: Number(sp.get('booking')) || 0,
      mbl_no: '',
      shipping_line: 0,
      vessel: 0,
      voyage_no: '',
      etd: '',
      eta: '',
      notes: '',
    },
  });

  const bookingId = watch('booking');
  const jobForBooking = useMemo(() => {
    const rows = bookings.data?.results ?? [];
    const b = rows.find((x) => x.id === Number(bookingId));
    return b?.job ?? null;
  }, [bookings.data?.results, bookingId]);

  useEffect(() => {
    const row = existing.data;
    if (!row) return;
    reset({
      booking: row.booking,
      mbl_no: row.mbl_no,
      shipping_line: row.shipping_line ?? 0,
      vessel: row.vessel ?? 0,
      voyage_no: row.voyage_no ?? '',
      etd: row.etd ?? '',
      eta: row.eta ?? '',
      notes: row.notes ?? '',
    });
  }, [existing.data, reset]);

  useEffect(() => {
    const b = Number(sp.get('booking'));
    if (b > 0 && editId == null) reset((prev) => ({ ...prev, booking: b }));
  }, [sp, editId, reset]);

  const mut = useMutation({
    mutationFn: async (data: Record<string, unknown>) => {
      const job = editId != null ? existing.data!.job : jobForBooking;
      if (!job) throw new Error('Select a booking to resolve the foundation job.');
      const payload = {
        job,
        booking: Number(data.booking),
        mbl_no: String(data.mbl_no).trim(),
        shipping_line: Number(data.shipping_line) > 0 ? Number(data.shipping_line) : null,
        vessel: Number(data.vessel) > 0 ? Number(data.vessel) : null,
        voyage_no: String(data.voyage_no ?? ''),
        etd: String(data.etd || '') || null,
        eta: String(data.eta || '') || null,
        notes: String(data.notes ?? ''),
      };
      if (editId != null) {
        const { booking: _bk, job: _j, ...upd } = payload;
        void _bk;
        void _j;
        return seaExportApi.updateMbl(editId, upd);
      }
      return seaExportApi.createMbl(payload);
    },
    onSuccess: async (saved) => {
      await qc.invalidateQueries({ queryKey: ['sea-export', 'mbls'] });
      navigate(`/app/sea-export/operations/mbls/${saved.id}`);
    },
  });

  if (lookups.isLoading || vessels.isLoading) {
    return <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>Loading lookups…</p>;
  }

  const lines = lookups.parties.filter((p) => Array.isArray(p.party_role_keys) && p.party_role_keys.includes('shipping_line'));

  return (
    <div className="space-y-6 max-w-lg">
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>{editId ? 'Edit MBL' : 'New MBL'}</h2>
      <form className="space-y-4" onSubmit={handleSubmit((d) => mut.mutate(d))}>
        {editId == null && (
          <div>
            <label className="block text-sm mb-1">Booking</label>
            <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('booking', { valueAsNumber: true })}>
              <option value={0}>Select booking</option>
              {(bookings.data?.results ?? []).map((b) => (
                <option key={b.id} value={b.id}>
                  {b.booking_no} · {b.booking_date}
                </option>
              ))}
            </select>
            {bookingId > 0 && jobForBooking && (
              <p className={`text-xs mt-1 ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>Foundation job id: {jobForBooking}</p>
            )}
          </div>
        )}
        <Input label="MBL number (manual)" {...register('mbl_no')} />
        <div>
          <label className="block text-sm mb-1">Carrier / shipping line</label>
          <select
            className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900"
            {...register('shipping_line', { valueAsNumber: true })}
          >
            <option value={0}>Optional</option>
            {(lines.length ? lines : lookups.parties).map((p) => (
              <option key={p.id} value={p.id}>
                {p.display_name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-sm mb-1">Vessel</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('vessel', { valueAsNumber: true })}>
            <option value={0}>Optional</option>
            {(vessels.data?.results ?? []).map((v) => (
              <option key={v.id} value={v.id}>
                {v.name}
              </option>
            ))}
          </select>
        </div>
        <Input label="Voyage" {...register('voyage_no')} />
        <Input label="ETD" type="date" {...register('etd')} />
        <Input label="ETA" type="date" {...register('eta')} />
        <Input label="Notes" {...register('notes')} />
        {mut.isError && <p className="text-red-500 text-sm">{formatApiError(mut.error)}</p>}
        <Button type="submit" disabled={mut.isPending}>
          Save
        </Button>
      </form>
    </div>
  );
}
