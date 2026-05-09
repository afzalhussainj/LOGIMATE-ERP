import { useEffect } from 'react';
import { useNavigate, useParams, useLocation } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { airImportApi } from '@/api/airImport';
import { foundationApi } from '@/api/foundation';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { useTheme } from '@/hooks/useTheme';
import { formatApiError } from '@/utils/apiError';

const schema = z.object({
  airline: z.union([z.literal(''), z.coerce.number().int().positive()]).optional(),
  mawb_no: z.string().min(3),
  flight_no: z.string().optional(),
  arrival_date: z.string().optional(),
  total_weight: z.string().optional(),
  total_pieces: z.union([z.literal(''), z.coerce.number().int().nonnegative()]).optional(),
  origin: z.string().optional(),
  destination: z.string().optional(),
  notes: z.string().optional(),
});

type FormData = z.infer<typeof schema>;

export function MawbFormPage() {
  const { isDark } = useTheme();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const { id } = useParams();
  const location = useLocation();
  const editId = location.pathname.endsWith('/edit') && id ? Number(id) : null;

  const parties = useQuery({
    queryKey: ['foundation', 'parties'],
    queryFn: () => foundationApi.listParties({ page_size: 300 }),
  });

  const existing = useQuery({
    queryKey: ['air-import', 'mawbs', editId],
    queryFn: () => airImportApi.getMawb(editId!),
    enabled: editId != null && Number.isFinite(editId),
  });

  const { register, handleSubmit, reset, formState: { errors } } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: {
      airline: '',
      mawb_no: '',
      flight_no: '',
      arrival_date: '',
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
      airline: row.airline ?? '',
      mawb_no: row.mawb_no,
      flight_no: row.flight_no ?? '',
      arrival_date: row.arrival_date ?? '',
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
        ...data,
        airline: data.airline === '' ? null : data.airline,
        total_pieces: data.total_pieces === '' ? null : data.total_pieces,
      };
      if (editId != null) return airImportApi.updateMawb(editId, payload);
      return airImportApi.createMawb(payload);
    },
    onSuccess: async (saved) => {
      await qc.invalidateQueries({ queryKey: ['air-import', 'mawbs'] });
      navigate(`/app/air-import/operations/mawbs/${saved.id}`);
    },
  });

  if (existing.isError && editId) {
    return <p className="text-red-500 text-sm">Could not load MAWB.</p>;
  }

  return (
    <div className="space-y-6 max-w-3xl">
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
        {editId != null ? 'Edit MAWB' : 'New MAWB'}
      </h2>
      <form className="space-y-4 grid md:grid-cols-2 gap-4" onSubmit={handleSubmit((d) => mut.mutate(d))}>
        <div className="md:col-span-2">
          <label className="block text-sm mb-1">Airline (party)</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('airline')}>
            <option value="">Optional</option>
            {(parties.data?.results ?? []).map((p) => (
              <option key={p.id} value={p.id}>
                {p.display_name}
              </option>
            ))}
          </select>
        </div>
        <Input label="MAWB number *" {...register('mawb_no')} error={errors.mawb_no?.message} />
        <Input label="Flight no" {...register('flight_no')} />
        <Input label="Arrival date" type="date" {...register('arrival_date')} />
        <Input label="Total weight" {...register('total_weight')} placeholder="e.g. 1000.000" />
        <Input label="Total pieces" type="number" {...register('total_pieces')} />
        <Input label="Origin" {...register('origin')} />
        <Input label="Destination" {...register('destination')} />
        <div className="md:col-span-2">
          <Input label="Notes" {...register('notes')} />
        </div>
        {mut.isError && <p className="text-red-500 text-sm md:col-span-2">{formatApiError(mut.error)}</p>}
        <div className="md:col-span-2 flex gap-3">
          <Button type="submit" isLoading={mut.isPending}>Save</Button>
          <Button type="button" variant="secondary" onClick={() => navigate('/app/air-import/operations/mawbs')}>
            Cancel
          </Button>
        </div>
      </form>
    </div>
  );
}
