import { useEffect, useMemo } from 'react';
import { useNavigate, useParams, useSearchParams, useLocation } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { airExportApi } from '@/api/airExport';
import { foundationApi } from '@/api/foundation';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { useTheme } from '@/hooks/useTheme';
import { formatApiError } from '@/utils/apiError';

const schema = z.object({
  mawb: z.coerce.number().int().positive('Select MAWB'),
  job: z.coerce.number().int().positive('Select export job'),
  hawb_no: z.string().min(2),
  consignee: z.coerce.number().int().positive(),
  shipper: z.union([z.literal(0), z.coerce.number().int().positive()]),
  weight: z.string().optional(),
  pieces: z.union([z.literal(''), z.coerce.number().int().nonnegative()]).optional(),
  goods_description: z.string().optional(),
  dimensions_json: z.string().optional(),
});

type FormData = z.infer<typeof schema>;

export function ExportHawbFormPage() {
  const { isDark } = useTheme();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [searchParams] = useSearchParams();
  const { id } = useParams();
  const location = useLocation();
  const editId = location.pathname.endsWith('/edit') && id ? Number(id) : null;

  const mawbs = useQuery({
    queryKey: ['air-export', 'mawbs', 'all'],
    queryFn: () => airExportApi.listMawbs({ page_size: 200 }),
  });

  const jobsQ = useQuery({
    queryKey: ['foundation', 'jobs', 'export-hawb-form'],
    queryFn: () => foundationApi.listJobs({ page_size: 500 }),
  });

  const parties = useQuery({
    queryKey: ['foundation', 'parties'],
    queryFn: () => foundationApi.listParties({ page_size: 400 }),
  });

  const existing = useQuery({
    queryKey: ['air-export', 'hawbs', editId],
    queryFn: () => airExportApi.getHawb(editId!),
    enabled: editId != null && Number.isFinite(editId),
  });

  const exportJobs = useMemo(
    () => (jobsQ.data?.results ?? []).filter((j) => j.module_type === 'air_export' && j.direction === 'export'),
    [jobsQ.data?.results],
  );

  const { register, handleSubmit, reset, formState: { errors } } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: {
      mawb: 0,
      job: 0,
      hawb_no: '',
      consignee: 0,
      shipper: 0,
      weight: '',
      pieces: '',
      goods_description: '',
      dimensions_json: '',
    },
  });

  useEffect(() => {
    const preMawb = searchParams.get('mawb');
    if (preMawb && editId == null) reset((v) => ({ ...v, mawb: Number(preMawb) }));
  }, [searchParams, editId, reset]);

  useEffect(() => {
    const row = existing.data;
    if (!row) return;
    const cd = row.cargo_details || {};
    reset({
      mawb: row.mawb,
      job: row.job,
      hawb_no: row.hawb_no,
      consignee: row.consignee,
      shipper: row.shipper ?? 0,
      weight: row.weight ?? '',
      pieces: row.pieces ?? '',
      goods_description: typeof cd.goods_description === 'string' ? cd.goods_description : '',
      dimensions_json: Array.isArray(cd.dimensions) ? JSON.stringify(cd.dimensions, null, 2) : '',
    });
  }, [existing.data, reset]);

  const mut = useMutation({
    mutationFn: async (data: FormData) => {
      let dimensions: unknown = [];
      if (data.dimensions_json?.trim()) {
        try {
          dimensions = JSON.parse(data.dimensions_json);
        } catch {
          throw new Error('Dimensions must be valid JSON array.');
        }
        if (!Array.isArray(dimensions)) throw new Error('Dimensions must be a JSON array.');
      }
      const cargo_details: Record<string, unknown> = {};
      if (data.goods_description?.trim()) cargo_details.goods_description = data.goods_description.trim();
      if (Array.isArray(dimensions) && dimensions.length) cargo_details.dimensions = dimensions;

      const payload = {
        mawb: data.mawb,
        job: data.job,
        hawb_no: data.hawb_no,
        consignee: data.consignee,
        shipper: data.shipper > 0 ? data.shipper : null,
        weight: data.weight?.trim() || null,
        pieces: data.pieces === '' ? null : data.pieces,
        cargo_details,
      };
      if (editId != null) return airExportApi.updateHawb(editId, payload);
      return airExportApi.createHawb(payload as Parameters<typeof airExportApi.createHawb>[0]);
    },
    onSuccess: async (saved) => {
      await qc.invalidateQueries({ queryKey: ['air-export'] });
      navigate(`/app/air-export/operations/hawbs/${saved.id}`);
    },
  });

  return (
    <div className="space-y-6 max-w-3xl">
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
        {editId ? 'Edit HAWB' : 'New export HAWB'}
      </h2>
      <form className="space-y-4" onSubmit={handleSubmit((d) => mut.mutate(d))}>
        <div>
          <label className="block text-sm mb-1">MAWB *</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('mawb', { valueAsNumber: true })}>
            <option value={0}>Select MAWB</option>
            {(mawbs.data?.results ?? []).map((m) => (
              <option key={m.id} value={m.id}>
                {m.mawb_no} ({m.status})
              </option>
            ))}
          </select>
          {errors.mawb?.message && <p className="text-red-500 text-xs mt-1">{errors.mawb.message}</p>}
        </div>

        <div>
          <label className="block text-sm mb-1">House job *</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('job', { valueAsNumber: true })}>
            <option value={0}>Select job</option>
            {exportJobs.map((j) => (
              <option key={j.id} value={j.id}>
                {j.job_no}
              </option>
            ))}
          </select>
          {errors.job?.message && <p className="text-red-500 text-xs mt-1">{errors.job.message}</p>}
        </div>

        <Input label="HAWB number *" {...register('hawb_no')} error={errors.hawb_no?.message} />

        <div>
          <label className="block text-sm mb-1">Consignee *</label>
          <select
            className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900"
            {...register('consignee', { valueAsNumber: true })}
          >
            <option value={0}>Select party</option>
            {(parties.data?.results ?? []).map((p) => (
              <option key={p.id} value={p.id}>
                {p.display_name}
              </option>
            ))}
          </select>
          {errors.consignee?.message && <p className="text-red-500 text-xs mt-1">{errors.consignee.message}</p>}
        </div>

        <div>
          <label className="block text-sm mb-1">Shipper</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('shipper', { valueAsNumber: true })}>
            <option value={0}>—</option>
            {(parties.data?.results ?? []).map((p) => (
              <option key={p.id} value={p.id}>
                {p.display_name}
              </option>
            ))}
          </select>
        </div>

        <div className="grid md:grid-cols-2 gap-4">
          <Input label="Weight (kg)" {...register('weight')} />
          <Input label="Pieces" {...register('pieces')} />
        </div>

        <Input label="Goods description" {...register('goods_description')} />
        <div>
          <label className="block text-sm mb-1">Dimensions JSON (optional array)</label>
          <textarea
            className="w-full border rounded-lg px-3 py-2 bg-white text-gray-900 font-mono text-xs min-h-[100px]"
            placeholder='[{"l":10,"w":10,"h":10,"unit":"cm"}]'
            {...register('dimensions_json')}
          />
        </div>

        {mut.isError && <p className="text-red-500 text-sm">{formatApiError(mut.error)}</p>}
        <div className="flex gap-3">
          <Button type="submit" isLoading={mut.isPending}>
            {editId ? 'Save' : 'Create'}
          </Button>
          <Button type="button" variant="secondary" onClick={() => navigate('/app/air-export/operations/hawbs')}>
            Cancel
          </Button>
        </div>
      </form>
    </div>
  );
}
