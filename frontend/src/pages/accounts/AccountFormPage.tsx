import { useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { accountsApi } from '@/api/accounts';
import { foundationApi } from '@/api/foundation';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { useTheme } from '@/hooks/useTheme';
import type { AccountType } from '@/types/accounts';

const schema = z.object({
  account_type: z.enum(['asset', 'liability', 'equity', 'revenue', 'expense']),
  code: z.string().min(1),
  name: z.string().min(1),
  currency: z.coerce.number().int().positive(),
  parent: z.union([z.coerce.number().int().positive(), z.literal(0)]).optional(),
  report_category: z.string().min(1),
  is_active: z.boolean(),
  is_locked: z.boolean(),
});

type FormData = z.infer<typeof schema>;

export function AccountFormPage() {
  const { isDark } = useTheme();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const params = useParams();
  const id = params.id ? Number(params.id) : null;

  const currencies = useQuery({ queryKey: ['foundation', 'currencies'], queryFn: foundationApi.listCurrencies });
  const chart = useQuery({ queryKey: ['accounts', 'chart'], queryFn: () => accountsApi.listChart() });

  const existing = id ? chart.data?.results.find((a) => a.id === id) : undefined;

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: {
      account_type: 'asset',
      code: '',
      name: '',
      currency: 0,
      parent: 0,
      report_category: 'other',
      is_active: true,
      is_locked: false,
    },
  });

  useEffect(() => {
    if (!existing) return;
    reset({
      account_type: existing.account_type as AccountType,
      code: existing.code,
      name: existing.name,
      currency: existing.currency,
      parent: existing.parent ?? 0,
      report_category: existing.report_category,
      is_active: existing.is_active,
      is_locked: existing.is_locked,
    });
  }, [existing, reset]);

  const mutation = useMutation({
    mutationFn: async (data: FormData) => {
      const payload = {
        account_type: data.account_type,
        code: data.code,
        name: data.name,
        currency: data.currency,
        parent: data.parent && data.parent > 0 ? data.parent : null,
        report_category: data.report_category,
        is_active: data.is_active,
        is_locked: data.is_locked,
      };
      if (id) return accountsApi.updateAccount(id, payload);
      return accountsApi.createAccount(payload);
    },
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['accounts', 'chart'] });
      navigate('/app/accounts/chart');
    },
  });

  const currencyOptions = currencies.data ?? [];

  return (
    <div className="space-y-6 max-w-3xl">
      <h2 className={`text-xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
        {id ? 'Edit account' : 'New account'}
      </h2>

      <form className="space-y-4" onSubmit={handleSubmit((d) => mutation.mutate(d))}>
        <div className="grid md:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm mb-1">Account type</label>
            <select
              className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900"
              {...register('account_type')}
            >
              <option value="asset">Asset</option>
              <option value="liability">Liability</option>
              <option value="equity">Equity</option>
              <option value="revenue">Revenue</option>
              <option value="expense">Expense</option>
            </select>
          </div>
          <Input label="Code" {...register('code')} error={errors.code?.message} />
          <Input label="Name" {...register('name')} error={errors.name?.message} />
          <div>
            <label className="block text-sm mb-1">Currency</label>
            <select
              className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900"
              {...register('currency', { valueAsNumber: true })}
            >
              <option value={0}>Select…</option>
              {currencyOptions.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.code} — {c.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-sm mb-1">Parent (optional)</label>
            <select
              className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900"
              {...register('parent', { valueAsNumber: true })}
            >
              <option value={0}>None</option>
              {(chart.data?.results ?? [])
                .filter((a) => !id || a.id !== id)
                .map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.code} {a.name}
                  </option>
                ))}
            </select>
          </div>
          <div>
            <label className="block text-sm mb-1">Report category</label>
            <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('report_category')}>
              <option value="other">Other</option>
              <option value="bs_asset">Balance sheet — asset</option>
              <option value="bs_liability">Balance sheet — liability</option>
              <option value="bs_equity">Balance sheet — equity</option>
              <option value="pnl_revenue">P&amp;L — revenue</option>
              <option value="pnl_expense">P&amp;L — expense</option>
              <option value="cash_bank">Cash / bank</option>
            </select>
          </div>
        </div>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" {...register('is_active')} />
          Active
        </label>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" {...register('is_locked')} />
          Locked (no postings)
        </label>

        {mutation.isError && (
          <p className="text-red-500 text-sm">Could not save account. Check codes and permissions.</p>
        )}

        <Button type="submit" isLoading={mutation.isPending}>
          Save
        </Button>
      </form>
    </div>
  );
}
