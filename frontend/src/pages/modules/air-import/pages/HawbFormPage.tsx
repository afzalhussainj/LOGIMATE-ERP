import { useEffect } from 'react';
import { useNavigate, useParams, useSearchParams, useLocation } from 'react-router-dom';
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
  mawb: z.coerce.number().int().positive('Select MAWB'),
  hawb_no: z.string().min(2),
  consignee: z.coerce.number().int().positive(),
  shipper: z.union([z.literal(0), z.coerce.number().int().positive()]),
  weight: z.string().optional(),
  pieces: z.union([z.literal(''), z.coerce.number().int().nonnegative()]).optional(),
  cargo_description: z.string().optional(),
});

type FormData = z.infer<typeof schema>;

export function HawbFormPage() {
  const { isDark } = useTheme();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [searchParams] = useSearchParams();
  const { id } = useParams();
  const location = useLocation();
  const isCreate = location.pathname.endsWith('/new');
  const isEdit = location.pathname.endsWith('/edit');
  const editId = isEdit && id ? Number(id) : null;

  const mawbs = useQuery({
    queryKey: ['air-import', 'mawbs', 'all'],
    queryFn: () => airImportApi.listMawbs({ page_size: 200 }),
  });

  const parties = useQuery({
    queryKey: ['foundation', 'parties'],
    queryFn: () => foundationApi.listParties({ page_size: 400 }),
  });

  const existing = useQuery({
    queryKey: ['air-import', 'hawbs', editId],
    queryFn: () => airImportApi.getHawb(editId!),
    enabled: editId != null && Number.isFinite(editId),
  });

  const { register, handleSubmit, reset, formState: { errors } } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: {
      mawb: 0,
      hawb_no: '',
      consignee: 0,
      shipper: 0,
      weight: '',
      pieces: '',
      cargo_description: '',
    },
  });

  useEffect(() => {
    const preMawb = searchParams.get('mawb');
    if (preMawb && isCreate) reset((v) => ({ ...v, mawb: Number(preMawb) }));
  }, [searchParams, isCreate, reset]);

  useEffect(() => {
    const row = existing.data;
    if (!row) return;
    reset({
      mawb: row.mawb,
      hawb_no: row.hawb_no,
      consignee: row.consignee,
      shipper: row.shipper ?? 0,
      weight: row.weight ?? '',
      pieces: row.pieces ?? '',
      cargo_description: typeof row.cargo_details?.description === 'string' ? row.cargo_details.description : '',
    });
  }, [existing.data, reset]);

  const mut = useMutation({
    mutationFn: async (data: FormData) => {
      const cargo_details =
        data.cargo_description?.trim() ? { description: data.cargo_description.trim() } : {};
      const payload = {
        mawb: data.mawb,
        hawb_no: data.hawb_no,
        consignee: data.consignee,
        shipper: data.shipper > 0 ? data.shipper : null,
        weight: data.weight?.trim() || null,
        pieces: data.pieces === '' ? null : data.pieces,
        cargo_details,
      };
      if (editId != null) return airImportApi.updateHawb(editId, payload);
      return airImportApi.createHawb(payload);
    },
    onSuccess: async (saved) => {
      await qc.invalidateQueries({ queryKey: ['air-import'] });
      navigate(`/app/air-import/operations/hawbs/${saved.id}`);
    },
  });

  if (existing.isError && editId) return <p className="text-red-500 text-sm">Could not load HAWB.</p>;

  return (
    <div className="space-y-6 max-w-3xl">
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
        {editId ? 'Edit HAWB' : 'New HAWB'}
      </h2>
      <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
        Saving creates a foundation job automatically (primary customer = consignee).
      </p>
      <form className="space-y-4 grid md:grid-cols-2 gap-4" onSubmit={handleSubmit((d) => mut.mutate(d))}>
        <div>
          <label className="block text-sm mb-1">MAWB *</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('mawb')}>
            <option value={0}>Select MAWB</option>
            {(mawbs.data?.results ?? []).map((m) => (
              <option key={m.id} value={m.id}>
                {m.mawb_no}
              </option>
            ))}
          </select>
          {errors.mawb?.message && <p className="text-red-500 text-xs mt-1">{String(errors.mawb.message)}</p>}
        </div>
        <Input label="HAWB number *" {...register('hawb_no')} error={errors.hawb_no?.message} />
        <div>
          <label className="block text-sm mb-1">Consignee *</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('consignee')}>
            <option value={0}>Select party</option>
            {(parties.data?.results ?? []).map((p) => (
              <option key={p.id} value={p.id}>
                {p.display_name}
              </option>
            ))}
          </select>
          {errors.consignee?.message && <p className="text-red-500 text-xs mt-1">{String(errors.consignee.message)}</p>}
        </div>
        <div>
          <label className="block text-sm mb-1">Shipper</label>
          <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('shipper')}>
            <option value={0}>Optional</option>
            {(parties.data?.results ?? []).map((p) => (
              <option key={p.id} value={p.id}>
                {p.display_name}
              </option>
            ))}
          </select>
        </div>
        <Input label="Weight" {...register('weight')} />
        <Input label="Pieces" type="number" {...register('pieces')} />
        <div className="md:col-span-2">
          <Input label="Cargo description" {...register('cargo_description')} placeholder="optional" />
        </div>
        {mut.isError && <p className="text-red-500 text-sm md:col-span-2">{formatApiError(mut.error)}</p>}
        <div className="md:col-span-2 flex gap-3">
          <Button type="submit" isLoading={mut.isPending}>
            Save
          </Button>
          <Button type="button" variant="secondary" onClick={() => navigate('/app/air-import/operations/hawbs')}>
            Cancel
          </Button>
        </div>
      </form>
    </div>
  );
}
