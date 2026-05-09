import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { foundationApi } from '@/api/foundation';
import type { JobModuleType, TradeDirection } from '@/types/foundation';
import { Button } from '@/components/ui/Button';
import { useTheme } from '@/hooks/useTheme';

const schema = z.object({
  module_type: z.string().min(1),
  direction: z.string().min(1),
  primary_customer: z.coerce.number().int().positive(),
  shipper: z.coerce.number().int().optional(),
  consignee: z.coerce.number().int().optional(),
  origin: z.string().optional(),
  destination: z.string().optional(),
});

type FormData = z.infer<typeof schema>;

export function JobCreatePage() {
  const { isDark } = useTheme();
  const queryClient = useQueryClient();
  const navigate = useNavigate();

  const parties = useQuery({
    queryKey: ['foundation', 'parties', 'for-job'],
    queryFn: () => foundationApi.listParties({ page_size: 300 }),
  });

  const { register, handleSubmit, formState: { errors } } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: {
      module_type: 'air_import',
      direction: 'import',
      primary_customer: undefined,
    },
  });

  const mutation = useMutation({
    mutationFn: (payload: FormData) =>
      foundationApi.createJob({
        ...payload,
        module_type: payload.module_type as JobModuleType,
        direction: payload.direction as TradeDirection,
      }),
    onSuccess: async (job) => {
      await queryClient.invalidateQueries({ queryKey: ['foundation', 'jobs'] });
      navigate(`/app/foundation/jobs/${job.id}`);
    },
  });

  return (
    <div className="space-y-6 max-w-3xl">
      <h1 className={`text-3xl font-serif ${isDark ? 'text-white' : 'text-gray-900'}`}>Create Job</h1>

      <form className="space-y-4" onSubmit={handleSubmit((d) => mutation.mutate(d))}>
        <div className="grid md:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm mb-1">Module type</label>
            <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('module_type')}>
              <option value="air_import">air_import</option>
              <option value="air_export">air_export</option>
              <option value="sea_import">sea_import</option>
              <option value="sea_export">sea_export</option>
              <option value="custom_clearance">custom_clearance</option>
              <option value="warehouse">warehouse</option>
              <option value="trucking">trucking</option>
            </select>
          </div>
          <div>
            <label className="block text-sm mb-1">Direction</label>
            <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('direction')}>
              <option value="import">import</option>
              <option value="export">export</option>
            </select>
          </div>
          <div>
            <label className="block text-sm mb-1">Primary customer</label>
            <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('primary_customer')}>
              <option value="">Select customer</option>
              {(parties.data?.results || []).map((p) => (
                <option key={p.id} value={p.id}>{p.code} - {p.display_name}</option>
              ))}
            </select>
            {errors.primary_customer?.message && <p className="text-red-500 text-xs">{errors.primary_customer.message}</p>}
          </div>
          <div>
            <label className="block text-sm mb-1">Shipper</label>
            <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('shipper')}>
              <option value="">Select shipper</option>
              {(parties.data?.results || []).map((p) => (
                <option key={p.id} value={p.id}>{p.code} - {p.display_name}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-sm mb-1">Consignee</label>
            <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('consignee')}>
              <option value="">Select consignee</option>
              {(parties.data?.results || []).map((p) => (
                <option key={p.id} value={p.id}>{p.code} - {p.display_name}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-sm mb-1">Origin</label>
            <input className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('origin')} />
          </div>
          <div>
            <label className="block text-sm mb-1">Destination</label>
            <input className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('destination')} />
          </div>
        </div>
        {mutation.isError && <p className="text-red-500 text-sm">Failed to create job.</p>}
        <div className="flex gap-3">
          <Button type="submit" isLoading={mutation.isPending}>Create Job</Button>
          <Button type="button" variant="secondary" onClick={() => navigate('/app/foundation/jobs')}>Cancel</Button>
        </div>
      </form>
    </div>
  );
}
