import { useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { customClearanceApi } from '@/api/customClearance';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { useTheme } from '@/hooks/useTheme';
import { formatApiError } from '@/utils/apiError';
import { useOperationalLookups } from '@/pages/opfinance/useOperationalLookups';

export function JobSheetFormPage() {
  const { isDark } = useTheme();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const lookups = useOperationalLookups();

  const { register, handleSubmit } = useForm({
    defaultValues: {
      job_date: new Date().toISOString().slice(0, 10),
      primary_customer: 0,
      vessel_place: '',
      shipper_reference: '',
      house_reference: '',
      packages: '' as unknown as number,
      weight_kg: '',
      shipment_handled_by: '',
    },
  });

  const mut = useMutation({
    mutationFn: (data: Record<string, unknown>) =>
      customClearanceApi.createJobSheet({
        job_date: data.job_date as string,
        primary_customer: Number(data.primary_customer),
        vessel_place: (data.vessel_place as string)?.trim() || '',
        shipper_reference: (data.shipper_reference as string)?.trim() || '',
        house_reference: (data.house_reference as string)?.trim() || '',
        packages: data.packages === '' || data.packages == null ? null : Number(data.packages),
        weight_kg: (data.weight_kg as string)?.trim() || null,
        shipment_handled_by: (data.shipment_handled_by as string)?.trim() || '',
      }),
    onSuccess: async (saved) => {
      await qc.invalidateQueries({ queryKey: ['custom-clearance', 'job-sheets'] });
      navigate(`/app/custom-clearance/operations/job-sheets/${saved.id}`);
    },
  });

  if (lookups.isLoading) return <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>Loading…</p>;

  const parties = lookups.parties.filter((p) => Array.isArray(p.party_role_keys) && p.party_role_keys.includes('customer'));

  return (
    <div className="space-y-6 max-w-lg">
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>New clearance job sheet</h2>
      <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
        Opens a new CC foundation job and links this sheet. HS-ready GD lines are added after creation.
      </p>
      <form
        className="space-y-4"
        onSubmit={handleSubmit((d) =>
          mut.mutate({
            ...d,
            primary_customer: Number(d.primary_customer),
          })
        )}
      >
        <Input label="Job date" type="date" {...register('job_date')} />
        <div>
          <label className="block text-sm mb-1">Customer</label>
          <select
            className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900"
            {...register('primary_customer', { valueAsNumber: true })}
          >
            <option value={0}>Select customer party</option>
            {(parties.length ? parties : lookups.parties).map((p) => (
              <option key={p.id} value={p.id}>
                {p.display_name}
              </option>
            ))}
          </select>
        </div>
        <Input label="Vessel / place" {...register('vessel_place')} />
        <Input label="Shipper reference" {...register('shipper_reference')} />
        <Input label="House reference (HAWB/HBL)" {...register('house_reference')} />
        <Input label="Packages" type="number" {...register('packages')} />
        <Input label="Weight (kg)" {...register('weight_kg')} />
        <Input label="Shipment handled by" {...register('shipment_handled_by')} />
        {mut.isError && <p className="text-red-500 text-sm">{formatApiError(mut.error)}</p>}
        <Button type="submit" disabled={mut.isPending}>
          Save
        </Button>
      </form>
    </div>
  );
}
