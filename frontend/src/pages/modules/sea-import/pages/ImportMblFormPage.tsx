import { useEffect } from 'react';
import { useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { seaImportApi } from '@/api/seaImport';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { useTheme } from '@/hooks/useTheme';
import { formatApiError } from '@/utils/apiError';
import { useOperationalLookups } from '@/pages/opfinance/useOperationalLookups';

export function ImportMblFormPage() {
  const { isDark } = useTheme();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const { id } = useParams();
  const [sp] = useSearchParams();
  const editId = id && id !== 'new' ? Number(id) : null;
  const lookups = useOperationalLookups();

  const bookings = useQuery({
    queryKey: ['sea-import', 'bookings', 'all'],
    queryFn: () => seaImportApi.listBookings({ page_size: 200 }),
    enabled: editId == null,
  });

  const ports = useQuery({
    queryKey: ['sea-import', 'ports'],
    queryFn: () => seaImportApi.listPorts({ page_size: 200 }),
  });

  const vessels = useQuery({
    queryKey: ['sea-import', 'vessels'],
    queryFn: () => seaImportApi.listVessels({ page_size: 200 }),
  });

  const existing = useQuery({
    queryKey: ['sea-import', 'mbl', editId],
    queryFn: () => seaImportApi.getMbl(editId!),
    enabled: editId != null && Number.isFinite(editId),
  });

  const { register, handleSubmit, reset } = useForm({
    defaultValues: {
      booking: Number(sp.get('booking')) || 0,
      mbl_no: '',
      shipping_line: 0,
      vessel: 0,
      voyage_no: '',
      pol: 0,
      pod: 0,
      etd: '',
      eta: '',
      notes: '',
    },
  });

  useEffect(() => {
    const row = existing.data;
    if (!row) return;
    reset({
      booking: row.booking,
      mbl_no: row.mbl_no,
      shipping_line: row.shipping_line,
      vessel: row.vessel ?? 0,
      voyage_no: row.voyage_no ?? '',
      pol: row.pol,
      pod: row.pod,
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
      const payload = {
        booking: Number(data.booking),
        mbl_no: String(data.mbl_no).trim(),
        shipping_line: Number(data.shipping_line),
        vessel: Number(data.vessel) > 0 ? Number(data.vessel) : null,
        voyage_no: String(data.voyage_no ?? ''),
        pol: Number(data.pol),
        pod: Number(data.pod),
        etd: String(data.etd || '') || null,
        eta: String(data.eta || '') || null,
        notes: String(data.notes ?? ''),
      };
      if (editId != null) {
        const { booking: _bk, ...upd } = payload;
        void _bk;
        return seaImportApi.updateMbl(editId, upd);
      }
      return seaImportApi.createMbl(payload as Parameters<typeof seaImportApi.createMbl>[0]);
    },
    onSuccess: async (saved) => {
      await qc.invalidateQueries({ queryKey: ['sea-import', 'mbls'] });
      navigate(`/app/sea-import/operations/mbls/${saved.id}`);
    },
  });

  if (lookups.isLoading || ports.isLoading || vessels.isLoading) {
    return <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>Loading lookups…</p>;
  }

  const carriers = lookups.parties.filter((p) => Array.isArray(p.party_role_keys) && p.party_role_keys.includes('shipping_line'));

  return (
    <div className="space-y-6 max-w-2xl">
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>{editId ? 'Edit MBL' : 'New MBL'}</h2>
      <form className="grid md:grid-cols-2 gap-4" onSubmit={handleSubmit((d) => mut.mutate(d))}>
        {!editId && (
          <div className="md:col-span-2">
            <label className="block text-sm mb-1">Booking</label>
            <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('booking', { valueAsNumber: true })}>
              <option value={0}>Select booking</option>
              {(bookings.data?.results ?? []).map((b) => (
                <option key={b.id} value={b.id}>
                  {b.booking_no} — job {b.job_no ?? b.job}
                </option>
              ))}
            </select>
          </div>
        )}
        <Input label="MBL number" className="md:col-span-2" {...register('mbl_no')} />
        <div className="md:col-span-2">
          <label className="block text-sm mb-1">Shipping line</label>
          <select
            className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900"
            {...register('shipping_line', { valueAsNumber: true })}
          >
            <option value={0}>Select carrier</option>
            {(carriers.length ? carriers : lookups.parties).map((p) => (
              <option key={p.id} value={p.id}>
                {p.display_name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-sm mb-1">POL</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('pol', { valueAsNumber: true })}>
            <option value={0}>Port</option>
            {(ports.data?.results ?? []).map((p) => (
              <option key={p.id} value={p.id}>
                {p.code} — {p.name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-sm mb-1">POD</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('pod', { valueAsNumber: true })}>
            <option value={0}>Port</option>
            {(ports.data?.results ?? []).map((p) => (
              <option key={p.id} value={p.id}>
                {p.code} — {p.name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-sm mb-1">Vessel (optional)</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('vessel', { valueAsNumber: true })}>
            <option value={0}>None</option>
            {(vessels.data?.results ?? []).map((v) => (
              <option key={v.id} value={v.id}>
                {v.name}
              </option>
            ))}
          </select>
        </div>
        <Input label="Voyage no" {...register('voyage_no')} />
        <Input label="ETD" type="date" {...register('etd')} />
        <Input label="ETA" type="date" {...register('eta')} />
        <Input label="Notes" className="md:col-span-2" {...register('notes')} />
        {mut.isError && <p className="text-red-500 text-sm md:col-span-2">{formatApiError(mut.error)}</p>}
        <div className="md:col-span-2">
          <Button type="submit" disabled={mut.isPending}>
            Save
          </Button>
        </div>
      </form>
    </div>
  );
}
