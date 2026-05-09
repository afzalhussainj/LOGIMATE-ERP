import { useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { MapPin } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { ToastStack } from '@/components/ui/ToastStack';
import { useToasts } from '@/hooks/useToasts';
import { useTenantSettingsQuery, useUpdateTenantSettingsMutation } from '@/hooks/queries/useTenantAdmin';
import { SettingsCard, SettingsSkeleton } from '@/pages/settings/SettingsShared';

const organizationSchema = z.object({
  location: z.string().min(2, 'Location is required'),
});

type OrganizationFormData = z.infer<typeof organizationSchema>;

export function OrganizationSettingsPage() {
  const { data, isLoading } = useTenantSettingsQuery();
  const updateMutation = useUpdateTenantSettingsMutation();
  const { toasts, pushToast, dismissToast } = useToasts();

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<OrganizationFormData>({
    resolver: zodResolver(organizationSchema),
    defaultValues: { location: '' },
  });

  useEffect(() => {
    if (!data) return;
    reset({ location: data.location || '' });
  }, [data, reset]);

  const onSubmit = handleSubmit(async (formData) => {
    try {
      await updateMutation.mutateAsync(formData);
      pushToast('success', 'Organization location updated.');
    } catch {
      pushToast('error', 'Could not save location.');
    }
  });

  return (
    <>
      <ToastStack toasts={toasts} onDismiss={dismissToast} />
      <SettingsCard title="Organization Details" subtitle="Manage basic information about your organization.">
        {isLoading ? (
          <SettingsSkeleton />
        ) : (
          <form onSubmit={onSubmit} className="space-y-6 max-w-2xl">
            <Input
              label="Headquarters Location"
              icon={MapPin}
              placeholder="e.g. San Francisco, CA"
              error={errors.location?.message}
              {...register('location')}
            />

            <Button type="submit" isLoading={updateMutation.isPending} className="min-w-40">
              Save Organization
            </Button>
          </form>
        )}
      </SettingsCard>
    </>
  );
}
