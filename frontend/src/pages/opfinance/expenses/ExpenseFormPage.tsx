import { useEffect } from 'react';
import { useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { useFieldArray, useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { airExportApi } from '@/api/airExport';
import { seaExportApi } from '@/api/seaExport';
import { seaImportApi } from '@/api/seaImport';
import { airImportApi } from '@/api/airImport';
import { customClearanceApi } from '@/api/customClearance';
import { truckingApi } from '@/api/trucking';
import { opfinanceApi } from '@/api/opfinance';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import {
  ShipmentRefsFields,
  emptyShipmentRefs,
  shipmentRefsFromRecord,
  shipmentRefsToPayload,
} from '@/components/opfinance';
import { useTheme } from '@/hooks/useTheme';
import { formatApiError } from '@/utils/apiError';
import { MODULE_TYPE_OPTIONS } from '@/pages/opfinance/expenseConstants';
import { useOperationalLookups } from '@/pages/opfinance/useOperationalLookups';
import type { JobModuleType } from '@/types/foundation';

const positiveDecimal = z
  .string()
  .min(1, 'Amount is required')
  .refine((s) => {
    const n = Number(s);
    return !Number.isNaN(n) && n > 0;
  }, 'Enter a positive decimal amount');

const lineSchema = z.object({
  expense_account: z.coerce.number().int().positive('Select an expense account'),
  description: z.string().optional(),
  amount: positiveDecimal,
  trucking_expense_category: z.string().optional(),
});

const schema = z.object({
  job: z.coerce.number().int().positive('Select a job'),
  module_type: z.string().min(1, 'Module type is required'),
  vendor_party: z.coerce.number().int().positive('Select a vendor'),
  document_date: z.string().min(1, 'Document date is required'),
  vendor_invoice_ref: z.string().optional(),
  currency: z.coerce.number().int().positive('Select currency'),
  exchange_rate: positiveDecimal,
  payable_account: z.coerce.number().int().positive('Select payable (liability) account'),
  narration: z.string().optional(),
  refs: z.object({
    hawb: z.string(),
    hbl: z.string(),
    mawb: z.string(),
    mbl: z.string(),
  }),
  lines: z.array(lineSchema).min(1, 'Add at least one line'),
  air_import_hawb: z.union([z.literal(0), z.coerce.number().int().positive()]),
  air_export_hawb: z.union([z.literal(0), z.coerce.number().int().positive()]),
  sea_import_hbl: z.union([z.literal(0), z.coerce.number().int().positive()]),
  sea_export_hbl: z.union([z.literal(0), z.coerce.number().int().positive()]),
  clearance_job_sheet: z.union([z.literal(0), z.coerce.number().int().positive()]),
  trucking_trip: z.union([z.literal(0), z.coerce.number().int().positive()]),
});

type FormData = z.infer<typeof schema>;

export function ExpenseFormPage() {
  const { isDark } = useTheme();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const params = useParams();
  const [searchParams] = useSearchParams();
  const editId = params.id ? Number(params.id) : null;

  const lookups = useOperationalLookups();

  const existing = useQuery({
    queryKey: ['opfinance', 'expenses', editId],
    queryFn: () => opfinanceApi.getExpense(editId!),
    enabled: editId != null && Number.isFinite(editId),
  });

  const {
    register,
    handleSubmit,
    control,
    reset,
    watch,
    setValue,
    formState: { errors },
  } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: {
      job: 0,
      module_type: 'air_import',
      vendor_party: 0,
      document_date: new Date().toISOString().slice(0, 10),
      vendor_invoice_ref: '',
      currency: 0,
      exchange_rate: '1',
      payable_account: 0,
      narration: '',
      refs: emptyShipmentRefs(),
      lines: [{ expense_account: 0, description: '', amount: '', trucking_expense_category: '' }],
      air_import_hawb: 0,
      air_export_hawb: 0,
      sea_import_hbl: 0,
      sea_export_hbl: 0,
      clearance_job_sheet: 0,
      trucking_trip: 0,
    },
  });

  const { fields, append, remove } = useFieldArray({ control, name: 'lines' });

  const jobId = watch('job');
  const moduleType = watch('module_type');
  const jobs = lookups.jobs;

  const hawbsAirImport = useQuery({
    queryKey: ['air-import', 'hawbs', 'job', jobId],
    queryFn: () => airImportApi.listHawbs({ job: jobId, page_size: 100 }),
    enabled: Number(jobId) > 0 && moduleType === 'air_import',
  });

  const hawbsAirExport = useQuery({
    queryKey: ['air-export', 'hawbs', 'job', jobId],
    queryFn: () => airExportApi.listHawbs({ job: jobId, page_size: 100 }),
    enabled: Number(jobId) > 0 && moduleType === 'air_export',
  });

  const hblsSeaImport = useQuery({
    queryKey: ['sea-import', 'hbls', 'job', jobId],
    queryFn: () => seaImportApi.listHbls({ job: jobId, page_size: 100 }),
    enabled: Number(jobId) > 0 && moduleType === 'sea_import',
  });

  const hblsSeaExport = useQuery({
    queryKey: ['sea-export', 'hbls', 'job', jobId],
    queryFn: () => seaExportApi.listHbls({ job: jobId, page_size: 100 }),
    enabled: Number(jobId) > 0 && moduleType === 'sea_export',
  });

  const jobSheetsCc = useQuery({
    queryKey: ['custom-clearance', 'job-sheets', 'job', jobId],
    queryFn: () => customClearanceApi.listJobSheets({ job: jobId, page_size: 100 }),
    enabled: Number(jobId) > 0 && moduleType === 'custom_clearance',
  });

  const tripsTrucking = useQuery({
    queryKey: ['trucking', 'trips', 'expense-form', jobId],
    queryFn: () => truckingApi.listTrips({ job: jobId, page_size: 200 }),
    enabled: Number(jobId) > 0 && moduleType === 'trucking',
  });

  useEffect(() => {
    const j = jobs.find((x) => x.id === Number(jobId));
    if (j) setValue('module_type', j.module_type as JobModuleType);
  }, [jobId, jobs, setValue]);

  useEffect(() => {
    if (editId != null) return;
    const j = searchParams.get('job');
    const h = searchParams.get('air_import_hawb');
    const he = searchParams.get('air_export_hawb');
    const hs = searchParams.get('sea_import_hbl');
    const hx = searchParams.get('sea_export_hbl');
    const cc = searchParams.get('clearance_job_sheet');
    const tt = searchParams.get('trucking_trip');
    if (j) setValue('job', Number(j), { shouldValidate: true });
    if (h) setValue('air_import_hawb', Number(h), { shouldValidate: true });
    if (he) setValue('air_export_hawb', Number(he), { shouldValidate: true });
    if (hs) setValue('sea_import_hbl', Number(hs), { shouldValidate: true });
    if (hx) setValue('sea_export_hbl', Number(hx), { shouldValidate: true });
    if (cc) setValue('clearance_job_sheet', Number(cc), { shouldValidate: true });
    if (tt) setValue('trucking_trip', Number(tt), { shouldValidate: true });
  }, [searchParams, setValue, editId]);

  useEffect(() => {
    const row = existing.data;
    if (!row || row.status !== 'draft') return;
    reset({
      job: row.job,
      module_type: row.module_type,
      vendor_party: row.vendor_party,
      document_date: row.document_date,
      vendor_invoice_ref: row.vendor_invoice_ref ?? '',
      currency: row.currency,
      exchange_rate: row.exchange_rate,
      payable_account: row.payable_account,
      narration: row.narration ?? '',
      refs: shipmentRefsFromRecord(row.shipment_refs),
      lines: (row.lines ?? []).map((ln) => ({
        expense_account: ln.expense_account,
        description: ln.description ?? '',
        amount: ln.amount,
        trucking_expense_category: ln.trucking_expense_category ?? '',
      })),
      air_import_hawb: row.air_import_hawb ?? 0,
      air_export_hawb: row.air_export_hawb ?? 0,
      sea_import_hbl: row.sea_import_hbl ?? 0,
      sea_export_hbl: row.sea_export_hbl ?? 0,
      clearance_job_sheet: row.clearance_job_sheet ?? 0,
      trucking_trip: row.trucking_trip ?? 0,
    });
  }, [existing.data, reset]);

  const mutation = useMutation({
    mutationFn: async (data: FormData) => {
      const payload = {
        job: data.job,
        module_type: data.module_type,
        vendor_party: data.vendor_party,
        document_date: data.document_date,
        vendor_invoice_ref: data.vendor_invoice_ref?.trim() || '',
        currency: data.currency,
        exchange_rate: data.exchange_rate,
        payable_account: data.payable_account,
        narration: data.narration?.trim() || '',
        shipment_refs: shipmentRefsToPayload(data.refs),
        air_import_hawb: data.module_type === 'air_import' && data.air_import_hawb > 0 ? data.air_import_hawb : null,
        air_export_hawb: data.module_type === 'air_export' && data.air_export_hawb > 0 ? data.air_export_hawb : null,
        sea_import_hbl: data.module_type === 'sea_import' && data.sea_import_hbl > 0 ? data.sea_import_hbl : null,
        sea_export_hbl: data.module_type === 'sea_export' && data.sea_export_hbl > 0 ? data.sea_export_hbl : null,
        clearance_job_sheet:
          data.module_type === 'custom_clearance' && data.clearance_job_sheet > 0 ? data.clearance_job_sheet : null,
        trucking_trip: data.module_type === 'trucking' && data.trucking_trip > 0 ? data.trucking_trip : null,
        lines: data.lines.map((ln) => ({
          expense_account: ln.expense_account,
          description: ln.description?.trim() || '',
          amount: ln.amount,
          trucking_expense_category:
            data.module_type === 'trucking' && (ln.trucking_expense_category ?? '').trim()
              ? (ln.trucking_expense_category ?? '').trim()
              : '',
        })),
      };
      if (editId != null) return opfinanceApi.updateExpense(editId, payload);
      return opfinanceApi.createExpense(payload);
    },
    onSuccess: async (saved) => {
      await qc.invalidateQueries({ queryKey: ['opfinance', 'expenses'] });
      navigate(`/app/opfinance/expenses/${saved.id}`);
    },
  });

  const row = existing.data;
  const blockedEdit = editId != null && existing.isSuccess && row && row.status !== 'draft';

  if (lookups.isLoading) {
    return <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>Loading accounts and jobs…</p>;
  }

  if (blockedEdit) {
    return (
      <div className="space-y-4">
        <p className="text-red-500 text-sm">Only draft expenses can be edited.</p>
        <Button type="button" variant="secondary" onClick={() => navigate(`/app/opfinance/expenses/${editId}`)}>
          Back to detail
        </Button>
      </div>
    );
  }

  const refsVal = watch('refs');

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
          {editId ? 'Edit expense' : 'New expense'}
        </h2>
        <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          Lines are entered manually; numbering is assigned on save. Module type must match the selected job.
        </p>
      </div>

      {lookups.expenseAccounts.length === 0 && (
        <p className="text-amber-600 text-sm">
          No active expense accounts in chart of accounts. Create expense-type GL accounts before posting operational
          expenses.
        </p>
      )}
      {lookups.payableCandidates.length === 0 && (
        <p className="text-amber-600 text-sm">
          No active liability accounts found for the payable side (e.g. accounts payable).
        </p>
      )}

      <form className="space-y-6" onSubmit={handleSubmit((d) => mutation.mutate(d))}>
        <div className="grid md:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm mb-1">Job</label>
            <select
              className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900"
              {...register('job', { valueAsNumber: true })}
            >
              <option value={0}>Select job</option>
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.job_no} — {j.module_type_display || j.module_type}
                </option>
              ))}
            </select>
            {errors.job?.message && <p className="text-red-500 text-xs mt-1">{errors.job.message}</p>}
          </div>

          <div>
            <label className="block text-sm mb-1">Module type</label>
            <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" {...register('module_type')}>
              {MODULE_TYPE_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>
                  {o.label}
                </option>
              ))}
            </select>
            {errors.module_type?.message && <p className="text-red-500 text-xs mt-1">{errors.module_type.message}</p>}
          </div>

          {moduleType === 'air_import' && Number(jobId) > 0 && (
            <div className="md:col-span-2">
              <label className="block text-sm mb-1">Air Import HAWB (optional)</label>
              <select
                className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900"
                {...register('air_import_hawb', { valueAsNumber: true })}
              >
                <option value={0}>None</option>
                {(hawbsAirImport.data?.results ?? []).map((h) => (
                  <option key={h.id} value={h.id}>
                    {h.hawb_no} — job {h.job_no ?? h.job}
                  </option>
                ))}
              </select>
              <p className={`text-xs mt-1 ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>
                Links posted amounts to this house bill for profitability filtering.
              </p>
            </div>
          )}

          {moduleType === 'sea_import' && Number(jobId) > 0 && (
            <div className="md:col-span-2">
              <label className="block text-sm mb-1">Sea Import HBL (optional)</label>
              <select
                className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900"
                {...register('sea_import_hbl', { valueAsNumber: true })}
              >
                <option value={0}>None</option>
                {(hblsSeaImport.data?.results ?? []).map((hb) => (
                  <option key={hb.id} value={hb.id}>
                    {hb.hbl_no} — job {hb.job_no ?? hb.job}
                  </option>
                ))}
              </select>
              <p className={`text-xs mt-1 ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>
                Links posted expense lines for profitability scoped to this HBL.
              </p>
            </div>
          )}

          {moduleType === 'sea_export' && Number(jobId) > 0 && (
            <div className="md:col-span-2">
              <label className="block text-sm mb-1">Sea Export HBL (optional)</label>
              <select
                className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900"
                {...register('sea_export_hbl', { valueAsNumber: true })}
              >
                <option value={0}>None</option>
                {(hblsSeaExport.data?.results ?? []).map((hb) => (
                  <option key={hb.id} value={hb.id}>
                    {hb.hbl_no} — job {hb.job_no ?? hb.job}
                  </option>
                ))}
              </select>
              <p className={`text-xs mt-1 ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>
                Vendor invoice reference is required when posting Sea Export expenses.
              </p>
            </div>
          )}

          {moduleType === 'custom_clearance' && Number(jobId) > 0 && (
            <div className="md:col-span-2">
              <label className="block text-sm mb-1">Clearance job sheet (optional)</label>
              <select
                className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900"
                {...register('clearance_job_sheet', { valueAsNumber: true })}
              >
                <option value={0}>None</option>
                {(jobSheetsCc.data?.results ?? []).map((sh) => (
                  <option key={sh.id} value={sh.id}>
                    {sh.job_no} — sheet {sh.id}
                  </option>
                ))}
              </select>
              <p className={`text-xs mt-1 ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>
                Links this expense to a clearance job sheet for profitability filtering.
              </p>
            </div>
          )}

          {moduleType === 'trucking' && Number(jobId) > 0 && (
            <div className="md:col-span-2">
              <label className="block text-sm mb-1">Trucking trip (optional)</label>
              <select
                className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900"
                {...register('trucking_trip', { valueAsNumber: true })}
              >
                <option value={0}>None</option>
                {(tripsTrucking.data?.results ?? []).map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.trip_no} — {t.container_no}
                  </option>
                ))}
              </select>
              <p className={`text-xs mt-1 ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>
                Links vendor cost to a trip for filtering and shipment references.
              </p>
            </div>
          )}

          {moduleType === 'air_export' && Number(jobId) > 0 && (
            <div className="md:col-span-2">
              <label className="block text-sm mb-1">Air Export HAWB (optional)</label>
              <select
                className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900"
                {...register('air_export_hawb', { valueAsNumber: true })}
              >
                <option value={0}>None</option>
                {(hawbsAirExport.data?.results ?? []).map((h) => (
                  <option key={h.id} value={h.id}>
                    {h.hawb_no} — job {h.job_no ?? h.job}
                  </option>
                ))}
              </select>
              <p className={`text-xs mt-1 ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>
                Links posted amounts to this export house bill for profitability filtering.
              </p>
            </div>
          )}

          <div>
            <label className="block text-sm mb-1">Vendor</label>
            <select
              className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900"
              {...register('vendor_party', { valueAsNumber: true })}
            >
              <option value={0}>Select party</option>
              {lookups.parties.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.display_name} ({p.code})
                </option>
              ))}
            </select>
            {errors.vendor_party?.message && <p className="text-red-500 text-xs mt-1">{errors.vendor_party.message}</p>}
          </div>

          <Input label="Document date" type="date" {...register('document_date')} error={errors.document_date?.message} />
          <Input
            label="Vendor invoice reference"
            {...register('vendor_invoice_ref')}
            error={errors.vendor_invoice_ref?.message}
            placeholder="optional"
          />

          <div>
            <label className="block text-sm mb-1">Currency</label>
            <select
              className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900"
              {...register('currency', { valueAsNumber: true })}
            >
              <option value={0}>Select currency</option>
              {lookups.currencies.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.code} — {c.name}
                </option>
              ))}
            </select>
            {errors.currency?.message && <p className="text-red-500 text-xs mt-1">{errors.currency.message}</p>}
          </div>

          <Input label="Exchange rate (doc → base)" {...register('exchange_rate')} error={errors.exchange_rate?.message} />

          <div className="md:col-span-2">
            <label className="block text-sm mb-1">Payable account (credit side)</label>
            <select
              className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900"
              {...register('payable_account', { valueAsNumber: true })}
            >
              <option value={0}>Select liability account</option>
              {lookups.payableCandidates.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.code} — {a.name}
                </option>
              ))}
            </select>
            {errors.payable_account?.message && (
              <p className="text-red-500 text-xs mt-1">{errors.payable_account.message}</p>
            )}
          </div>

          <div className="md:col-span-2">
            <Input label="Narration" {...register('narration')} error={errors.narration?.message} placeholder="optional" />
          </div>
        </div>

        <ShipmentRefsFields value={refsVal} onChange={(next) => setValue('refs', next)} />

        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h3 className={`text-sm font-semibold ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>Lines</h3>
            <Button
              type="button"
              variant="secondary"
              onClick={() =>
                append({ expense_account: 0, description: '', amount: '', trucking_expense_category: '' })
              }
            >
              Add line
            </Button>
          </div>
          {errors.lines?.message && <p className="text-red-500 text-xs">{errors.lines.message}</p>}
          <div className="space-y-4">
            {fields.map((field, idx) => (
              <div
                key={field.id}
                className={`grid md:grid-cols-12 gap-3 items-end p-3 rounded-lg border ${
                  isDark ? 'border-gray-800 bg-gray-950/40' : 'border-gray-200 bg-gray-50'
                }`}
              >
                <div className="md:col-span-4">
                  <label className="block text-xs mb-1">Expense GL</label>
                  <select
                    className="w-full border rounded-lg px-2 py-2 bg-white text-gray-900 text-sm"
                    {...register(`lines.${idx}.expense_account`, { valueAsNumber: true })}
                  >
                    <option value={0}>Select</option>
                    {lookups.expenseAccounts.map((a) => (
                      <option key={a.id} value={a.id}>
                        {a.code} — {a.name}
                      </option>
                    ))}
                  </select>
                  {errors.lines?.[idx]?.expense_account?.message && (
                    <p className="text-red-500 text-xs mt-1">{errors.lines[idx]?.expense_account?.message}</p>
                  )}
                </div>
                <div className="md:col-span-5">
                  <Input label="Description" {...register(`lines.${idx}.description`)} placeholder="optional" />
                </div>
                <div className="md:col-span-2">
                  <Input label="Amount" {...register(`lines.${idx}.amount`)} />
                  {errors.lines?.[idx]?.amount?.message && (
                    <p className="text-red-500 text-xs mt-1">{errors.lines[idx]?.amount?.message}</p>
                  )}
                </div>
                {moduleType === 'trucking' && (
                  <div className="md:col-span-12">
                    <label className="block text-xs mb-1">Trucking category (optional)</label>
                    <select
                      className="w-full border rounded-lg px-2 py-2 bg-white text-gray-900 text-sm"
                      {...register(`lines.${idx}.trucking_expense_category`)}
                    >
                      <option value="">—</option>
                      <option value="fuel">Fuel</option>
                      <option value="toll">Toll</option>
                      <option value="driver_charges">Driver charges</option>
                      <option value="maintenance">Maintenance</option>
                      <option value="other">Other</option>
                    </select>
                  </div>
                )}
                <div className="md:col-span-1 flex justify-end">
                  <Button type="button" variant="secondary" disabled={fields.length <= 1} onClick={() => remove(idx)}>
                    ✕
                  </Button>
                </div>
              </div>
            ))}
          </div>
        </div>

        {mutation.isError && <p className="text-red-500 text-sm">{formatApiError(mutation.error)}</p>}

        <div className="flex gap-3">
          <Button type="submit" isLoading={mutation.isPending}>
            {editId ? 'Save changes' : 'Create draft'}
          </Button>
          <Button type="button" variant="secondary" onClick={() => navigate('/app/opfinance/expenses')}>
            Cancel
          </Button>
        </div>
      </form>
    </div>
  );
}
