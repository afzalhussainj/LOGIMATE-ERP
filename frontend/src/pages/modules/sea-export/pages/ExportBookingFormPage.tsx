import { useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { seaExportApi } from '@/api/seaExport';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { useTheme } from '@/hooks/useTheme';
import { formatApiError } from '@/utils/apiError';
import { useOperationalLookups } from '@/pages/opfinance/useOperationalLookups';

export function ExportBookingFormPage() {
  const { isDark } = useTheme();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const { id } = useParams();
  const editId = id && id !== 'new' ? Number(id) : null;
  const lookups = useOperationalLookups();

  const ports = useQuery({
    queryKey: ['sea-export', 'ports', 'all'],
    queryFn: () => seaExportApi.listPorts({ page_size: 500 }),
  });

  const existing = useQuery({
    queryKey: ['sea-export', 'booking', editId],
    queryFn: () => seaExportApi.getBooking(editId!),
    enabled: editId != null && Number.isFinite(editId),
  });

  const { register, handleSubmit, reset } = useForm({
    defaultValues: {
      booking_date: new Date().toISOString().slice(0, 10),
      customer: 0,
      shipper: 0,
      pol: 0,
      pod: 0,
      final_destination: '',
      freight_type: 'prepaid',
      service_type: 'fcl',
      incoterms: 'FOB',
      notes: '',
    },
  });

  useEffect(() => {
    const row = existing.data;
    if (!row) return;
    reset({
      booking_date: row.booking_date,
      customer: row.customer,
      shipper: row.shipper,
      pol: row.pol,
      pod: row.pod,
      final_destination: row.final_destination ?? '',
      freight_type: row.freight_type,
      service_type: row.service_type,
      incoterms: row.incoterms,
      notes: row.notes ?? '',
    });
  }, [existing.data, reset]);

  const mut = useMutation({
    mutationFn: async (data: Record<string, unknown>) => {
      if (editId != null) {
        return seaExportApi.updateBooking(editId, data as Parameters<typeof seaExportApi.updateBooking>[1]);
      }
      return seaExportApi.createBooking(
        data as Parameters<typeof seaExportApi.createBooking>[0],
      );
    },
    onSuccess: async (saved) => {
      await qc.invalidateQueries({ queryKey: ['sea-export', 'bookings'] });
      navigate(`/app/sea-export/operations/bookings/${saved.id}`);
    },
  });

  if (lookups.isLoading || ports.isLoading) {
    return <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>Loading…</p>;
  }

  const portOpts = ports.data?.results ?? [];
  const customerParties = lookups.parties.filter((p) => Array.isArray(p.party_role_keys) && p.party_role_keys.includes('customer'));
  const shipperParties = lookups.parties.filter((p) => Array.isArray(p.party_role_keys) && p.party_role_keys.includes('shipper'));

  return (
    <div className="space-y-6 max-w-lg">
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
        {editId ? 'Edit booking' : 'New booking'}
      </h2>
      <form
        className="space-y-4"
        onSubmit={handleSubmit((d) =>
          mut.mutate({
            booking_date: d.booking_date,
            customer: Number(d.customer),
            shipper: Number(d.shipper),
            pol: Number(d.pol),
            pod: Number(d.pod),
            final_destination: (d.final_destination as string).trim(),
            freight_type: d.freight_type,
            service_type: d.service_type,
            incoterms: d.incoterms,
            notes: (d.notes as string).trim(),
          }),
        )}
      >
        <Input label="Booking date" type="date" {...register('booking_date')} />
        <div>
          <label className="block text-sm mb-1">Customer</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('customer', { valueAsNumber: true })}>
            <option value={0}>Select customer</option>
            {(customerParties.length ? customerParties : lookups.parties).map((p) => (
              <option key={p.id} value={p.id}>
                {p.display_name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-sm mb-1">Shipper</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('shipper', { valueAsNumber: true })}>
            <option value={0}>Select shipper</option>
            {(shipperParties.length ? shipperParties : lookups.parties).map((p) => (
              <option key={p.id} value={p.id}>
                {p.display_name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-sm mb-1">POL</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('pol', { valueAsNumber: true })}>
            <option value={0}>Select port</option>
            {portOpts.map((p) => (
              <option key={p.id} value={p.id}>
                {p.code} — {p.name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-sm mb-1">POD</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('pod', { valueAsNumber: true })}>
            <option value={0}>Select port</option>
            {portOpts.map((p) => (
              <option key={p.id} value={p.id}>
                {p.code} — {p.name}
              </option>
            ))}
          </select>
        </div>
        <Input label="Final destination" {...register('final_destination')} />
        <div>
          <label className="block text-sm mb-1">Freight</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('freight_type')}>
            <option value="prepaid">Prepaid</option>
            <option value="collect">Collect</option>
          </select>
        </div>
        <div>
          <label className="block text-sm mb-1">Service</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('service_type')}>
            <option value="fcl">FCL</option>
            <option value="lcl">LCL</option>
          </select>
        </div>
        <div>
          <label className="block text-sm mb-1">Incoterms</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('incoterms')}>
            {['EXW', 'FCA', 'CPT', 'CIP', 'DAP', 'DPU', 'DDP', 'FAS', 'FOB', 'CFR', 'CIF'].map((c) => (
              <option key={c} value={c}>
                {c}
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
