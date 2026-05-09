import { useEffect, useState } from 'react';
import type { AxiosError } from 'axios';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { BadgeDollarSign, CalendarRange } from 'lucide-react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { ToastStack } from '@/components/ui/ToastStack';
import { useToasts } from '@/hooks/useToasts';
import { useTenantSettingsQuery, useUpdateTenantSettingsMutation } from '@/hooks/queries/useTenantAdmin';
import { SettingsCard, SettingsSkeleton } from '@/pages/settings/SettingsShared';
import { accountsApi } from '@/api/accounts';
import { foundationApi } from '@/api/foundation';

const financeSchema = z
  .object({
    currency: z.string().min(3, 'Currency is required'),
    financial_year_start: z.string().regex(/^\d{2}-\d{2}$/, 'Format must be MM-DD'),
    financial_year_end: z.string().regex(/^\d{2}-\d{2}$/, 'Format must be MM-DD'),
  })
  .refine(
    (values) => {
      const [startMonth, startDay] = values.financial_year_start.split('-').map(Number);
      const [endMonth, endDay] = values.financial_year_end.split('-').map(Number);
      const startDate = new Date(2000, startMonth - 1, startDay);
      const endDate = new Date(2000, endMonth - 1, endDay);
      return endDate.getTime() > startDate.getTime();
    },
    {
      path: ['financial_year_end'],
      message: 'Financial year end must be after start date',
    }
  );

type FinanceFormData = z.infer<typeof financeSchema>;

function AccountingEngineCard() {
  const qc = useQueryClient();
  const { pushToast } = useToasts();
  const [baseCurrency, setBaseCurrency] = useState(0);
  const [lockDate, setLockDate] = useState('');

  const currencies = useQuery({
    queryKey: ['foundation', 'currencies'],
    queryFn: foundationApi.listCurrencies,
  });

  const cfgQuery = useQuery({
    queryKey: ['accounts', 'configuration'],
    queryFn: async () => {
      try {
        return await accountsApi.getConfiguration();
      } catch (e) {
        const ax = e as AxiosError;
        if (ax.response?.status === 404) return null;
        throw e;
      }
    },
  });

  useEffect(() => {
    if (!cfgQuery.data) return;
    setBaseCurrency(cfgQuery.data.base_currency);
    setLockDate(cfgQuery.data.transaction_lock_date ?? '');
  }, [cfgQuery.data]);

  const saveMut = useMutation({
    mutationFn: async () => {
      const payload = {
        base_currency: baseCurrency,
        transaction_lock_date: lockDate ? lockDate : null,
      };
      if (!cfgQuery.data) return accountsApi.createConfiguration(payload);
      return accountsApi.patchConfiguration(payload);
    },
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['accounts', 'configuration'] });
      pushToast('success', 'Accounting configuration saved.');
    },
    onError: () => pushToast('error', 'Unable to save accounting configuration.'),
  });

  return (
    <SettingsCard
      title="Accounting engine"
      subtitle="Base currency for GL posting and optional transaction lock date (dates on or before the lock cannot be posted)."
    >
      {cfgQuery.isLoading ? (
        <SettingsSkeleton />
      ) : (
        <div className="space-y-4 max-w-3xl">
          {!cfgQuery.data && (
            <p className="text-sm text-amber-700 dark:text-amber-300">
              Accounting is not initialized yet. Choose a base currency from your tenant currency master and save.
            </p>
          )}
          <div>
            <label className="block text-sm font-medium text-gray-900 dark:text-white mb-1.5">Base currency (GL)</label>
            <select
              className="w-full bg-white text-gray-900 rounded-lg border border-black py-3 px-4"
              value={baseCurrency}
              onChange={(e) => setBaseCurrency(Number(e.target.value))}
            >
              <option value={0}>Select currency…</option>
              {(currencies.data ?? []).map((c) => (
                <option key={c.id} value={c.id}>
                  {c.code} — {c.name}
                </option>
              ))}
            </select>
          </div>
          <Input
            label="Transaction lock date (optional)"
            type="date"
            value={lockDate}
            onChange={(e) => setLockDate(e.target.value)}
          />
          <Button type="button" isLoading={saveMut.isPending} className="min-w-40" onClick={() => saveMut.mutate()}>
            {cfgQuery.data ? 'Update accounting' : 'Initialize accounting'}
          </Button>
        </div>
      )}
    </SettingsCard>
  );
}

export function FinanceSettingsPage() {
  const { data, isLoading } = useTenantSettingsQuery();
  const updateMutation = useUpdateTenantSettingsMutation();
  const { toasts, pushToast, dismissToast } = useToasts();

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<FinanceFormData>({
    resolver: zodResolver(financeSchema),
    defaultValues: {
      currency: 'USD',
      financial_year_start: '',
      financial_year_end: '',
    },
  });

  useEffect(() => {
    if (!data) return;
    reset({
      currency: data.currency || 'USD',
      financial_year_start: data.financial_year_start || '',
      financial_year_end: data.financial_year_end || '',
    });
  }, [data, reset]);

  const onSubmit = handleSubmit(async (formData) => {
    try {
      await updateMutation.mutateAsync(formData);
      pushToast('success', 'Finance settings updated.');
    } catch {
      pushToast('error', 'Unable to update finance settings.');
    }
  });

  return (
    <>
      <ToastStack toasts={toasts} onDismiss={dismissToast} />
      <SettingsCard title="Financial Settings" subtitle="Configure currency and financial year boundaries.">
        {isLoading ? (
          <SettingsSkeleton />
        ) : (
          <form onSubmit={onSubmit} className="space-y-6 max-w-3xl">
            <Input
              label="Base Currency"
              icon={BadgeDollarSign}
              placeholder="USD"
              error={errors.currency?.message}
              {...register('currency')}
            />

            <div className="grid md:grid-cols-2 gap-4">
              <Input
                label="Financial year start (MM-DD)"
                type="text"
                icon={CalendarRange}
                placeholder="01-01"
                error={errors.financial_year_start?.message}
                {...register('financial_year_start')}
              />
              <Input
                label="Financial year end (MM-DD)"
                type="text"
                icon={CalendarRange}
                placeholder="12-31"
                error={errors.financial_year_end?.message}
                {...register('financial_year_end')}
              />
            </div>

            <Button type="submit" isLoading={updateMutation.isPending} className="min-w-40">
              Save Finance
            </Button>
          </form>
        )}
      </SettingsCard>

      <div className="mt-8">
        <AccountingEngineCard />
      </div>
    </>
  );
}
