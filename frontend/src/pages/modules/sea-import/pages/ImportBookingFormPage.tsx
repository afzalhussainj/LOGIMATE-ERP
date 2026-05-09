import { useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { seaImportApi } from '@/api/seaImport';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { useTheme } from '@/hooks/useTheme';
import { formatApiError } from '@/utils/apiError';
import { useOperationalLookups } from '@/pages/opfinance/useOperationalLookups';

export function ImportBookingFormPage() {
  const { isDark } = useTheme();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const { id } = useParams();
  const editId = id && id !== 'new' ? Number(id) : null;
  const lookups = useOperationalLookups();

  const existing = useQuery({
    queryKey: ['sea-import', 'booking', editId],
    queryFn: () => seaImportApi.getBooking(editId!),
    enabled: editId != null && Number.isFinite(editId),
  });

  const { register, handleSubmit, reset } = useForm({
    defaultValues: {
      booking_date: new Date().toISOString().slice(0, 10),
      customer: 0,
      notes: '',
    },
  });

  useEffect(() => {
    const row = existing.data;
    if (!row) return;
    reset({
      booking_date: row.booking_date,
      customer: row.customer,
      notes: row.notes ?? '',
    });
  }, [existing.data, reset]);

  const mut = useMutation({
    mutationFn: async (data: { booking_date: string; customer: number; notes: string }) => {
      if (editId != null) {
        return seaImportApi.updateBooking(editId, {
          booking_date: data.booking_date,
          customer: data.customer,
          notes: data.notes.trim(),
        });
      }
      return seaImportApi.createBooking({
        booking_date: data.booking_date,
        customer: data.customer,
        notes: data.notes.trim(),
      });
    },
    onSuccess: async (saved) => {
      await qc.invalidateQueries({ queryKey: ['sea-import', 'bookings'] });
      navigate(`/app/sea-import/operations/bookings/${saved.id}`);
    },
  });

  if (lookups.isLoading) return <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>Loading…</p>;

  const parties = lookups.parties.filter((p) => Array.isArray(p.party_role_keys) && p.party_role_keys.includes('customer'));

  return (
    <div className="space-y-6 max-w-lg">
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
        {editId ? 'Edit booking' : 'New booking'}
      </h2>
      <form
        className="space-y-4"
        onSubmit={handleSubmit((d) => mut.mutate({ ...d, customer: Number(d.customer) }))}
      >
        <Input label="Booking date" type="date" {...register('booking_date')} />
        <div>
          <label className="block text-sm mb-1">Customer</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('customer', { valueAsNumber: true })}>
            <option value={0}>Select customer party</option>
            {(parties.length ? parties : lookups.parties).map((p) => (
              <option key={p.id} value={p.id}>
                {p.display_name}
              </option>
            ))}
          </select>
        </div>
        <Input label="Notes" {...register('notes')} />
        {mut.isError && <p className="text-red-500 text-sm">{formatApiError(mut.error)}</p>}
        <Button type="submit" disabled={mut.isPending}>
          Save
        </Button>
      </form>
    </div>
  );
}
