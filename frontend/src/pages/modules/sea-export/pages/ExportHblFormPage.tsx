import { useEffect } from 'react';
import { useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { seaExportApi } from '@/api/seaExport';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { useTheme } from '@/hooks/useTheme';
import { formatApiError } from '@/utils/apiError';
import { useOperationalLookups } from '@/pages/opfinance/useOperationalLookups';

export function ExportHblFormPage() {
  const { isDark } = useTheme();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const { id } = useParams();
  const [sp] = useSearchParams();
  const editId = id && id !== 'new' ? Number(id) : null;
  const lookups = useOperationalLookups();

  const mbls = useQuery({
    queryKey: ['sea-export', 'mbls', 'all'],
    queryFn: () => seaExportApi.listMbls({ page_size: 200 }),
    enabled: editId == null,
  });

  const existing = useQuery({
    queryKey: ['sea-export', 'hbl', editId],
    queryFn: () => seaExportApi.getHbl(editId!),
    enabled: editId != null && Number.isFinite(editId),
  });

  const { register, handleSubmit, reset } = useForm({
    defaultValues: {
      mbl: Number(sp.get('mbl')) || 0,
      hbl_no: '',
      shipper: 0,
      consignee: 0,
      notify_party: 0,
      cargo_description: '',
      cbm: '',
      packages: '',
      gross_weight_kg: '',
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
      notify_party: row.notify_party ?? 0,
      cargo_description: row.cargo_description ?? '',
      cbm: row.cbm,
      packages: row.packages != null ? String(row.packages) : '',
      gross_weight_kg: row.gross_weight_kg ?? '',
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
        notify_party: Number(data.notify_party) > 0 ? Number(data.notify_party) : null,
        cargo_description: String(data.cargo_description ?? ''),
        cbm: String(data.cbm).trim(),
        packages: String(data.packages || '').trim() ? Number(data.packages) : null,
        gross_weight_kg: String(data.gross_weight_kg || '').trim() || null,
      };
      if (editId != null) {
        const { mbl: _m, ...upd } = payload;
        void _m;
        return seaExportApi.updateHbl(editId, upd);
      }
      return seaExportApi.createHbl(payload as Parameters<typeof seaExportApi.createHbl>[0]);
    },
    onSuccess: async (saved) => {
      await qc.invalidateQueries({ queryKey: ['sea-export', 'hbls'] });
      navigate(`/app/sea-export/operations/hbls/${saved.id}`);
    },
  });

  if (lookups.isLoading) return <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>Loading…</p>;

  const shippers = lookups.parties.filter((p) => Array.isArray(p.party_role_keys) && p.party_role_keys.includes('shipper'));
  const consignees = lookups.parties.filter((p) => Array.isArray(p.party_role_keys) && p.party_role_keys.includes('consignee'));

  return (
    <div className="space-y-6 max-w-lg">
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>{editId ? 'Edit HBL' : 'New HBL'}</h2>
      <form className="space-y-4" onSubmit={handleSubmit((d) => mut.mutate(d))}>
        {editId == null && (
          <div>
            <label className="block text-sm mb-1">MBL</label>
            <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('mbl', { valueAsNumber: true })}>
              <option value={0}>Select MBL</option>
              {(mbls.data?.results ?? []).map((m) => (
                <option key={m.id} value={m.id}>
                  {m.mbl_no}
                </option>
              ))}
            </select>
          </div>
        )}
        <Input label="HBL number" {...register('hbl_no')} />
        <div>
          <label className="block text-sm mb-1">Shipper</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('shipper', { valueAsNumber: true })}>
            <option value={0}>Select</option>
            {(shippers.length ? shippers : lookups.parties).map((p) => (
              <option key={p.id} value={p.id}>
                {p.display_name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-sm mb-1">Consignee</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('consignee', { valueAsNumber: true })}>
            <option value={0}>Select</option>
            {(consignees.length ? consignees : lookups.parties).map((p) => (
              <option key={p.id} value={p.id}>
                {p.display_name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-sm mb-1">Notify (optional)</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('notify_party', { valueAsNumber: true })}>
            <option value={0}>—</option>
            {lookups.parties.map((p) => (
              <option key={p.id} value={p.id}>
                {p.display_name}
              </option>
            ))}
          </select>
        </div>
        <Input label="CBM (manual)" {...register('cbm')} />
        <Input label="Packages" {...register('packages')} />
        <Input label="Gross weight (kg)" {...register('gross_weight_kg')} />
        <div>
          <label className="block text-sm mb-1">Cargo description</label>
          <textarea className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900 min-h-[80px]" {...register('cargo_description')} />
        </div>
        {mut.isError && <p className="text-red-500 text-sm">{formatApiError(mut.error)}</p>}
        <Button type="submit" disabled={mut.isPending}>
          Save
        </Button>
      </form>
    </div>
  );
}
