import { useEffect } from 'react';
import { useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { seaExportApi } from '@/api/seaExport';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { useTheme } from '@/hooks/useTheme';
import { formatApiError } from '@/utils/apiError';

export function ExportContainerFormPage() {
  const { isDark } = useTheme();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const { id } = useParams();
  const [sp] = useSearchParams();
  const editId = id && id !== 'new' ? Number(id) : null;

  const hbls = useQuery({
    queryKey: ['sea-export', 'hbls', 'all'],
    queryFn: () => seaExportApi.listHbls({ page_size: 200 }),
    enabled: editId == null,
  });

  const { register, handleSubmit, reset } = useForm({
    defaultValues: {
      hbl: Number(sp.get('hbl')) || 0,
      container_no: '',
      size_ft: 40 as 20 | 40,
      equipment_type: '',
      seal_no: '',
      gross_weight_kg: '',
      net_weight_kg: '',
    },
  });

  useEffect(() => {
    const h = Number(sp.get('hbl'));
    if (h > 0 && editId == null) reset((prev) => ({ ...prev, hbl: h }));
  }, [sp, editId, reset]);

  const mut = useMutation({
    mutationFn: async (data: Record<string, unknown>) => {
      const payload = {
        hbl: Number(data.hbl),
        container_no: String(data.container_no).trim(),
        size_ft: Number(data.size_ft) === 20 ? 20 : 40,
        equipment_type: String(data.equipment_type ?? ''),
        seal_no: String(data.seal_no ?? ''),
        gross_weight_kg: String(data.gross_weight_kg || '').trim() || null,
        net_weight_kg: String(data.net_weight_kg || '').trim() || null,
      };
      return seaExportApi.createContainer(payload as Parameters<typeof seaExportApi.createContainer>[0]);
    },
    onSuccess: async (saved) => {
      await qc.invalidateQueries({ queryKey: ['sea-export', 'containers'] });
      navigate(`/app/sea-export/operations/containers/${saved.id}`);
    },
  });

  if (editId != null) {
    return <p className="text-sm text-gray-600 dark:text-gray-400">Container edit not implemented — use detail transitions.</p>;
  }

  return (
    <div className="space-y-6 max-w-lg">
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>New container</h2>
      <form className="space-y-4" onSubmit={handleSubmit((d) => mut.mutate(d))}>
        <div>
          <label className="block text-sm mb-1">HBL</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('hbl', { valueAsNumber: true })}>
            <option value={0}>Select HBL</option>
            {(hbls.data?.results ?? []).map((h) => (
              <option key={h.id} value={h.id}>
                {h.hbl_no}
              </option>
            ))}
          </select>
        </div>
        <Input label="Container number" {...register('container_no')} />
        <div>
          <label className="block text-sm mb-1">Size</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('size_ft', { valueAsNumber: true })}>
            <option value={20}>20</option>
            <option value={40}>40</option>
          </select>
        </div>
        <Input label="Equipment type" {...register('equipment_type')} />
        <Input label="Seal" {...register('seal_no')} />
        <Input label="Gross weight (kg)" {...register('gross_weight_kg')} />
        <Input label="Net weight (kg)" {...register('net_weight_kg')} />
        {mut.isError && <p className="text-red-500 text-sm">{formatApiError(mut.error)}</p>}
        <Button type="submit" disabled={mut.isPending}>
          Save
        </Button>
      </form>
    </div>
  );
}
