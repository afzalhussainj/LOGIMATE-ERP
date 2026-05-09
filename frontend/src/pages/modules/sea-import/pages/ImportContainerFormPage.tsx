import { useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { seaImportApi } from '@/api/seaImport';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { useTheme } from '@/hooks/useTheme';
import { formatApiError } from '@/utils/apiError';

export function ImportContainerFormPage() {
  const { isDark } = useTheme();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [sp] = useSearchParams();

  const hbls = useQuery({
    queryKey: ['sea-import', 'hbls', 'all'],
    queryFn: () => seaImportApi.listHbls({ page_size: 200 }),
  });

  const { register, handleSubmit, reset } = useForm({
    defaultValues: {
      hbl: Number(sp.get('hbl')) || 0,
      container_no: '',
      size_ft: 40 as 20 | 40,
      equipment_type: '',
      seal_no: '',
    },
  });

  useEffect(() => {
    const h = Number(sp.get('hbl'));
    if (h > 0) reset((prev) => ({ ...prev, hbl: h }));
  }, [sp, reset]);

  const mut = useMutation({
    mutationFn: (data: Record<string, unknown>) =>
      seaImportApi.createContainer({
        hbl: Number(data.hbl),
        container_no: String(data.container_no).trim(),
        size_ft: Number(data.size_ft) === 20 ? 20 : 40,
        equipment_type: String(data.equipment_type ?? '').trim(),
        seal_no: String(data.seal_no ?? '').trim(),
      }),
    onSuccess: async (saved) => {
      await qc.invalidateQueries({ queryKey: ['sea-import', 'containers'] });
      navigate(`/app/sea-import/operations/containers/${saved.id}`);
    },
  });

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
                {h.hbl_no} — job {h.job_no ?? h.job}
              </option>
            ))}
          </select>
        </div>
        <Input label="Container number" {...register('container_no')} />
        <div>
          <label className="block text-sm mb-1">Size (ft)</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('size_ft', { valueAsNumber: true })}>
            <option value={20}>20</option>
            <option value={40}>40</option>
          </select>
        </div>
        <Input label="Equipment type" {...register('equipment_type')} placeholder="GP / HC / RF" />
        <Input label="Seal" {...register('seal_no')} />
        {mut.isError && <p className="text-red-500 text-sm">{formatApiError(mut.error)}</p>}
        <Button type="submit" disabled={mut.isPending}>
          Save
        </Button>
      </form>
    </div>
  );
}
