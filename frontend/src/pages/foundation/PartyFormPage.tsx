import { useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { foundationApi } from '@/api/foundation';
import type { PartyRoleKey, FinancialClassification } from '@/types/foundation';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { useTheme } from '@/hooks/useTheme';

const schema = z.object({
  code: z.string().min(2),
  display_name: z.string().min(2),
  legal_name: z.string().optional(),
  financial_classification: z.string().min(1),
  currency: z.coerce.number().int().positive(),
  party_role_csv: z.string().min(1),
  email: z.string().email().optional().or(z.literal('')),
});

type FormData = z.infer<typeof schema>;

export function PartyFormPage() {
  const { isDark } = useTheme();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const params = useParams();
  const id = params.id ? Number(params.id) : null;

  const currencies = useQuery({ queryKey: ['foundation', 'currencies'], queryFn: foundationApi.listCurrencies });
  const parties = useQuery({ queryKey: ['foundation', 'parties', 'all'], queryFn: () => foundationApi.listParties({ page_size: 200 }) });
  const existing = id ? parties.data?.results.find((p) => p.id === id) : null;

  const { register, handleSubmit, reset, formState: { errors } } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: {
      code: '',
      display_name: '',
      legal_name: '',
      financial_classification: 'none',
      currency: 0,
      party_role_csv: 'customer',
      email: '',
    },
  });

  useEffect(() => {
    if (!existing) return;
    reset({
      code: existing.code,
      display_name: existing.display_name,
      legal_name: existing.legal_name || '',
      financial_classification: existing.financial_classification,
      currency: existing.currency,
      party_role_csv: (existing.party_role_keys || []).join(','),
      email: existing.email || '',
    });
  }, [existing, reset]);

  const mutation = useMutation({
    mutationFn: async (data: FormData) => {
      const payload = {
        ...data,
        financial_classification: data.financial_classification as FinancialClassification,
        party_role_keys: data.party_role_csv
          .split(',')
          .map((v) => v.trim())
          .filter(Boolean) as PartyRoleKey[],
      };
      if (id) return foundationApi.updateParty(id, payload);
      return foundationApi.createParty(payload);
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['foundation', 'parties'] });
      navigate('/app/foundation/parties');
    },
  });

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className={`text-3xl font-serif ${isDark ? 'text-white' : 'text-gray-900'}`}>{id ? 'Edit Party' : 'Create Party'}</h1>
      </div>
      <form className="space-y-4" onSubmit={handleSubmit((d) => mutation.mutate(d))}>
        <div className="grid md:grid-cols-2 gap-4">
          <Input label="Code" {...register('code')} error={errors.code?.message} />
          <Input label="Display name" {...register('display_name')} error={errors.display_name?.message} />
          <Input label="Legal name" {...register('legal_name')} error={errors.legal_name?.message} />
          <Input label="Email" {...register('email')} error={errors.email?.message} />
          <div>
            <label className="block text-sm mb-1">Financial classification</label>
            <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('financial_classification')}>
              <option value="none">none</option>
              <option value="debtor_local">debtor_local</option>
              <option value="debtor_foreign">debtor_foreign</option>
              <option value="creditor_local">creditor_local</option>
              <option value="creditor_foreign">creditor_foreign</option>
              <option value="nvocc_liability">nvocc_liability</option>
              <option value="clearing_agent_liability">clearing_agent_liability</option>
            </select>
          </div>
          <div>
            <label className="block text-sm mb-1">Currency</label>
            <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('currency')}>
              <option value="">Select currency</option>
              {(currencies.data || []).map((c) => (
                <option key={c.id} value={c.id}>{c.code} - {c.name}</option>
              ))}
            </select>
            {errors.currency?.message && <p className="text-red-500 text-xs mt-1">{errors.currency.message}</p>}
          </div>
          <Input label="Party roles (comma separated)" {...register('party_role_csv')} error={errors.party_role_csv?.message} />
        </div>

        {mutation.isError && <p className="text-red-500 text-sm">Failed to save party.</p>}
        <div className="flex gap-3">
          <Button type="submit" isLoading={mutation.isPending}>{id ? 'Update Party' : 'Create Party'}</Button>
          <Button type="button" variant="secondary" onClick={() => navigate('/app/foundation/parties')}>Cancel</Button>
        </div>
      </form>
    </div>
  );
}
