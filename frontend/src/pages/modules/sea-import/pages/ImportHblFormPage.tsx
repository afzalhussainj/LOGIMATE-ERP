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

export function ImportHblFormPage() {
  const { isDark } = useTheme();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const { id } = useParams();
  const [sp] = useSearchParams();
  const editId = id && id !== 'new' ? Number(id) : null;
  const lookups = useOperationalLookups();

  const mbls = useQuery({
    queryKey: ['sea-import', 'mbls', 'all'],
    queryFn: () => seaImportApi.listMbls({ page_size: 200 }),
    enabled: editId == null,
  });

  const existing = useQuery({
    queryKey: ['sea-import', 'hbl', editId],
    queryFn: () => seaImportApi.getHbl(editId!),
    enabled: editId != null && Number.isFinite(editId),
  });

  const { register, handleSubmit, reset } = useForm({
    defaultValues: {
      mbl: Number(sp.get('mbl')) || 0,
      hbl_no: '',
      shipper: 0,
      consignee: 0,
      gross_weight: '',
      packages: '',
      arrival_acknowledged_at: '',
    },
  });

  useEffect(() => {
    const row = existing.data;
    if (!row) return;
    reset({
      mbl: row.mbl,
      hbl_no: row.hbl_no,
      shipper: row.shipper,
      consignee: row.consignee,
      gross_weight: row.gross_weight ?? '',
      packages: row.packages != null ? String(row.packages) : '',
      arrival_acknowledged_at: row.arrival_acknowledged_at?.slice(0, 16) ?? '',
    });
  }, [existing.data, reset]);

  useEffect(() => {
    const m = Number(sp.get('mbl'));
    if (m > 0 && editId == null) reset((prev) => ({ ...prev, mbl: m }));
  }, [sp, editId, reset]);

  const mut = useMutation({
    mutationFn: async (data: Record<string, unknown>) => {
      const payload = {
        mbl: Number(data.mbl),
        hbl_no: String(data.hbl_no).trim(),
        shipper: Number(data.shipper),
        consignee: Number(data.consignee),
        gross_weight: String(data.gross_weight || '').trim() || null,
        packages: String(data.packages || '').trim() ? Number(data.packages) : null,
        arrival_acknowledged_at: String(data.arrival_acknowledged_at || '').trim() || null,
      };
      if (editId != null) {
        const { mbl: _m, ...upd } = payload;
        void _m;
        return seaImportApi.updateHbl(editId, upd);
      }
      return seaImportApi.createHbl(payload as Parameters<typeof seaImportApi.createHbl>[0]);
    },
    onSuccess: async (saved) => {
      await qc.invalidateQueries({ queryKey: ['sea-import', 'hbls'] });
      navigate(`/app/sea-import/operations/hbls/${saved.id}`);
    },
  });

  if (lookups.isLoading) return <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>Loading…</p>;

  return (
    <div className="space-y-6 max-w-2xl">
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>{editId ? 'Edit HBL' : 'New HBL'}</h2>
      <form className="grid md:grid-cols-2 gap-4" onSubmit={handleSubmit((d) => mut.mutate(d))}>
        {!editId && (
          <div className="md:col-span-2">
            <label className="block text-sm mb-1">MBL</label>
            <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('mbl', { valueAsNumber: true })}>
              <option value={0}>Select MBL</option>
              {(mbls.data?.results ?? []).map((m) => (
                <option key={m.id} value={m.id}>
                  {m.mbl_no} — booking {m.booking}
                </option>
              ))}
            </select>
          </div>
        )}
        <Input label="HBL number" className="md:col-span-2" {...register('hbl_no')} />
        <div>
          <label className="block text-sm mb-1">Shipper</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('shipper', { valueAsNumber: true })}>
            <option value={0}>Party</option>
            {lookups.parties.map((p) => (
              <option key={p.id} value={p.id}>
                {p.display_name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-sm mb-1">Consignee</label>
          <select
            className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900"
            {...register('consignee', { valueAsNumber: true })}
          >
            <option value={0}>Party</option>
            {lookups.parties.map((p) => (
              <option key={p.id} value={p.id}>
                {p.display_name}
              </option>
            ))}
          </select>
        </div>
        <Input label="Gross weight (kg)" {...register('gross_weight')} />
        <Input label="Packages" {...register('packages')} />
        <Input label="Arrival acknowledged (local datetime)" type="datetime-local" className="md:col-span-2" {...register('arrival_acknowledged_at')} />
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
