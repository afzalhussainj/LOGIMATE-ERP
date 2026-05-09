import { useEffect, useMemo } from 'react';
import { useNavigate, useParams, useLocation } from 'react-router-dom';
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
  job: z.coerce.number().int().positive('Select export job'),
  airline: z.union([z.literal(''), z.coerce.number().int().positive()]).optional(),
  mawb_no: z.string().min(3),
  flight_no: z.string().optional(),
  departure_date: z.string().optional(),
  total_weight: z.string().optional(),
  total_pieces: z.union([z.literal(''), z.coerce.number().int().nonnegative()]).optional(),
  origin: z.string().optional(),
  destination: z.string().optional(),
  notes: z.string().optional(),
});

type FormData = z.infer<typeof schema>;

export function ExportMawbFormPage() {
  const { isDark } = useTheme();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const { id } = useParams();
  const location = useLocation();
  const editId = location.pathname.endsWith('/edit') && id ? Number(id) : null;

  const jobsQ = useQuery({
    queryKey: ['foundation', 'jobs', 'export-mawb-form'],
    queryFn: () => foundationApi.listJobs({ page_size: 500 }),
  });

  const parties = useQuery({
    queryKey: ['foundation', 'parties'],
    queryFn: () => foundationApi.listParties({ page_size: 300 }),
  });

  const existing = useQuery({
    queryKey: ['air-export', 'mawbs', editId],
    queryFn: () => airExportApi.getMawb(editId!),
    enabled: editId != null && Number.isFinite(editId),
  });

  const exportJobs = useMemo(
    () => (jobsQ.data?.results ?? []).filter((j) => j.module_type === 'air_export' && j.direction === 'export'),
    [jobsQ.data?.results],
  );

  const { register, handleSubmit, reset, formState: { errors } } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: {
      job: 0,
      airline: '',
      mawb_no: '',
      flight_no: '',
      departure_date: '',
      total_weight: '',
      total_pieces: '',
      origin: '',
      destination: '',
      notes: '',
    },
  });

  useEffect(() => {
    const row = existing.data;
    if (!row) return;
    reset({
      job: row.job,
      airline: row.airline ?? '',
      mawb_no: row.mawb_no,
      flight_no: row.flight_no ?? '',
      departure_date: row.departure_date ?? '',
      total_weight: row.total_weight ?? '',
      total_pieces: row.total_pieces ?? '',
      origin: row.origin ?? '',
      destination: row.destination ?? '',
      notes: row.notes ?? '',
    });
  }, [existing.data, reset]);

  const mut = useMutation({
    mutationFn: async (data: FormData) => {
      const payload = {
        job: data.job,
        airline: data.airline === '' ? null : data.airline,
        mawb_no: data.mawb_no,
        flight_no: data.flight_no?.trim() || '',
        departure_date: data.departure_date?.trim() || null,
        total_weight: data.total_weight?.trim() || null,
        total_pieces: data.total_pieces === '' ? null : data.total_pieces,
        origin: data.origin?.trim() || '',
        destination: data.destination?.trim() || '',
        notes: data.notes?.trim() || '',
      };
      if (editId != null) return airExportApi.updateMawb(editId, payload);
      return airExportApi.createMawb(payload as Parameters<typeof airExportApi.createMawb>[0]);
    },
    onSuccess: async (saved) => {
      await qc.invalidateQueries({ queryKey: ['air-export', 'mawbs'] });
      navigate(`/app/air-export/operations/mawbs/${saved.id}`);
    },
  });

  return (
    <div className="space-y-6 max-w-3xl">
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
        {editId ? 'Edit MAWB' : 'New export MAWB'}
      </h2>
      <form className="space-y-4" onSubmit={handleSubmit((d) => mut.mutate(d))}>
        <div>
          <label className="block text-sm mb-1">Export job *</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('job', { valueAsNumber: true })}>
            <option value={0}>Select job</option>
            {exportJobs.map((j) => (
              <option key={j.id} value={j.id}>
                {j.job_no} — {j.primary_customer_name ?? `Party #${j.primary_customer}`}
              </option>
            ))}
          </select>
          {errors.job?.message && <p className="text-red-500 text-xs mt-1">{errors.job.message}</p>}
          {jobsQ.isSuccess && exportJobs.length === 0 && (
            <p className="text-amber-600 text-xs mt-1">No air_export jobs found — create one in Foundation.</p>
          )}
        </div>

        <div>
          <label className="block text-sm mb-1">Airline</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('airline')}>
            <option value="">—</option>
            {(parties.data?.results ?? []).map((p) => (
              <option key={p.id} value={p.id}>
                {p.display_name}
              </option>
            ))}
          </select>
        </div>

        <Input label="MAWB number *" {...register('mawb_no')} error={errors.mawb_no?.message} />
        <Input label="Flight" {...register('flight_no')} />
        <Input label="Departure date" type="date" {...register('departure_date')} />
        <div className="grid md:grid-cols-2 gap-4">
          <Input label="Origin" {...register('origin')} />
          <Input label="Destination" {...register('destination')} />
        </div>
        <div className="grid md:grid-cols-2 gap-4">
          <Input label="Total weight" {...register('total_weight')} placeholder="e.g. 1234.567" />
          <Input label="Total pieces" {...register('total_pieces')} />
        </div>
        <Input label="Notes" {...register('notes')} />

        {mut.isError && <p className="text-red-500 text-sm">{formatApiError(mut.error)}</p>}
        <div className="flex gap-3">
          <Button type="submit" isLoading={mut.isPending}>
            {editId ? 'Save' : 'Create'}
          </Button>
          <Button type="button" variant="secondary" onClick={() => navigate('/app/air-export/operations/mawbs')}>
            Cancel
          </Button>
        </div>
      </form>
    </div>
  );
}
