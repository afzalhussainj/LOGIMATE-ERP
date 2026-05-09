import { useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { seaExportApi } from '@/api/seaExport';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { useTheme } from '@/hooks/useTheme';
import { formatApiError } from '@/utils/apiError';

export function ExportLoadPlanFormPage() {
  const { isDark } = useTheme();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [sp] = useSearchParams();

  const vessels = useQuery({
    queryKey: ['sea-export', 'vessels'],
    queryFn: () => seaExportApi.listVessels({ page_size: 200 }),
  });

  const mbls = useQuery({
    queryKey: ['sea-export', 'mbls', 'all'],
    queryFn: () => seaExportApi.listMbls({ page_size: 200 }),
  });

  const { register, handleSubmit, reset } = useForm({
    defaultValues: {
      vessel: 0,
      voyage_no: '',
      sailing_date: new Date().toISOString().slice(0, 10),
      remarks: '',
      mbl: Number(sp.get('mbl')) || 0,
    },
  });

  useEffect(() => {
    const m = Number(sp.get('mbl'));
    if (m > 0) reset((prev) => ({ ...prev, mbl: m }));
  }, [sp, reset]);

  const mut = useMutation({
    mutationFn: (data: Record<string, unknown>) =>
      seaExportApi.createLoadPlan({
        vessel: Number(data.vessel) > 0 ? Number(data.vessel) : null,
        voyage_no: String(data.voyage_no ?? ''),
        sailing_date: String(data.sailing_date || '') || null,
        remarks: String(data.remarks ?? ''),
        mbl: Number(data.mbl) > 0 ? Number(data.mbl) : null,
      }),
    onSuccess: async (saved) => {
      await qc.invalidateQueries({ queryKey: ['sea-export', 'load-plans'] });
      navigate(`/app/sea-export/operations/load-plans/${saved.id}`);
    },
  });

  return (
    <div className="space-y-6 max-w-lg">
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>New load plan</h2>
      <form className="space-y-4" onSubmit={handleSubmit((d) => mut.mutate(d))}>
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
        <Input label="Sailing date" type="date" {...register('sailing_date')} />
        <div>
          <label className="block text-sm mb-1">MBL context</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('mbl', { valueAsNumber: true })}>
            <option value={0}>Optional</option>
            {(mbls.data?.results ?? []).map((m) => (
              <option key={m.id} value={m.id}>
                {m.mbl_no}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-sm mb-1">Remarks</label>
          <textarea className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900 min-h-[72px]" {...register('remarks')} />
        </div>
        {mut.isError && <p className="text-red-500 text-sm">{formatApiError(mut.error)}</p>}
        <Button type="submit" disabled={mut.isPending}>
          Create
        </Button>
      </form>
    </div>
  );
}
