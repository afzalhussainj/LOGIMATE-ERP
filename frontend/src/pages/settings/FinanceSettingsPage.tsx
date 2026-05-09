import { useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { BadgeDollarSign, CalendarRange } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { ToastStack } from '@/components/ui/ToastStack';
import { useToasts } from '@/hooks/useToasts';
import { useTenantSettingsQuery, useUpdateTenantSettingsMutation } from '@/hooks/queries/useTenantAdmin';
import { SettingsCard, SettingsSkeleton } from '@/pages/settings/SettingsShared';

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
    </>
  );
}
