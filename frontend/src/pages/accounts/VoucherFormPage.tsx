import { useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useFieldArray, useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { accountsApi } from '@/api/accounts';
import { foundationApi } from '@/api/foundation';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { useTheme } from '@/hooks/useTheme';
import { formatApiError } from '@/utils/apiError';

const lineSchema = z.object({
  account: z.coerce.number().int().positive(),
  currency: z.coerce.number().int().positive(),
  exchange_rate: z.string().min(1),
  debit: z.string(),
  credit: z.string(),
  party: z.string().optional(),
  job: z.string().optional(),
});

const schema = z.object({
  voucher_type: z.enum(['jv', 'bpv', 'brv', 'cpv', 'crv', 'bank_book', 'cash_book']),
  voucher_date: z.string().min(1),
  reference_no: z.string().optional(),
  narration: z.string().optional(),
  lines: z.array(lineSchema).min(1),
});

type FormData = z.infer<typeof schema>;

export function VoucherFormPage() {
  const { isDark } = useTheme();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const params = useParams();
  const id = params.id ? Number(params.id) : null;

  const chart = useQuery({ queryKey: ['accounts', 'chart'], queryFn: () => accountsApi.listChart() });
  const currencies = useQuery({ queryKey: ['foundation', 'currencies'], queryFn: foundationApi.listCurrencies });
  const parties = useQuery({
    queryKey: ['foundation', 'parties', 'acct-form'],
    queryFn: () => foundationApi.listParties({ page_size: 200 }),
  });
  const jobs = useQuery({
    queryKey: ['foundation', 'jobs', 'acct-form'],
    queryFn: () => foundationApi.listJobs({ page_size: 200 }),
  });

  const voucherQ = useQuery({
    queryKey: ['accounts', 'voucher', id],
    queryFn: () => accountsApi.getVoucher(id!),
    enabled: !!id,
  });

  const {
    register,
    control,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: {
      voucher_type: 'jv',
      voucher_date: new Date().toISOString().slice(0, 10),
      reference_no: '',
      narration: '',
      lines: [
        { account: 0, currency: 0, exchange_rate: '1', debit: '0', credit: '0', party: '', job: '' },
        { account: 0, currency: 0, exchange_rate: '1', debit: '0', credit: '0', party: '', job: '' },
      ],
    },
  });

  const { fields, append, remove } = useFieldArray({ control, name: 'lines' });

  useEffect(() => {
    const v = voucherQ.data;
    if (!v || !id) return;
    reset({
      voucher_type: v.voucher_type,
      voucher_date: v.voucher_date,
      reference_no: v.reference_no ?? '',
      narration: v.narration ?? '',
      lines: v.lines.map((ln) => ({
        account: ln.account,
        currency: ln.currency,
        exchange_rate: String(ln.exchange_rate),
        debit: ln.debit,
        credit: ln.credit,
        party: ln.party ? String(ln.party) : '',
        job: ln.job ? String(ln.job) : '',
      })),
    });
  }, [voucherQ.data, id, reset]);

  const mutation = useMutation({
    mutationFn: async (data: FormData) => {
      const lines = data.lines.map((ln, i) => ({
        line_no: i + 1,
        account: ln.account,
        currency: ln.currency,
        exchange_rate: ln.exchange_rate,
        debit: ln.debit || '0',
        credit: ln.credit || '0',
        party: ln.party ? Number(ln.party) : null,
        job: ln.job ? Number(ln.job) : null,
      }));
      const payload = {
        voucher_type: data.voucher_type,
        voucher_date: data.voucher_date,
        reference_no: data.reference_no,
        narration: data.narration,
        lines,
      };
      if (id) return accountsApi.updateVoucher(id, payload);
      return accountsApi.createVoucher(payload);
    },
    onSuccess: async (v) => {
      await qc.invalidateQueries({ queryKey: ['accounts', 'vouchers'] });
      navigate(`/app/accounts/vouchers/${v.id}`);
    },
    onError: () => {},
  });

  const accountsList = chart.data?.results ?? [];
  const curList = currencies.data ?? [];
  const partyResults = parties.data?.results ?? [];
  const jobResults = jobs.data?.results ?? [];

  return (
    <div className="space-y-6 max-w-5xl">
      <h2 className={`text-xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
        {id ? 'Edit voucher' : 'New voucher'}
      </h2>

      <form
        className="space-y-6"
        onSubmit={handleSubmit((d) => mutation.mutate(d))}
      >
        <div className="grid md:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm mb-1">Voucher type</label>
            <select
              className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900"
              {...register('voucher_type')}
            >
              <option value="jv">Journal voucher</option>
              <option value="bpv">Bank payment</option>
              <option value="brv">Bank receipt</option>
              <option value="cpv">Cash payment</option>
              <option value="crv">Cash receipt</option>
              <option value="bank_book">Bank book</option>
              <option value="cash_book">Cash book</option>
            </select>
          </div>
          <Input label="Voucher date" type="date" {...register('voucher_date')} error={errors.voucher_date?.message} />
          <Input label="Reference no." {...register('reference_no')} />
          <Input label="Narration" {...register('narration')} />
        </div>

        <div className="space-y-3">
          <div className="flex justify-between items-center">
            <h3 className={`font-medium ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>Lines</h3>
            <Button
              type="button"
              variant="secondary"
              onClick={() =>
                append({
                  account: 0,
                  currency: 0,
                  exchange_rate: '1',
                  debit: '0',
                  credit: '0',
                  party: '',
                  job: '',
                })
              }
            >
              Add line
            </Button>
          </div>

          {fields.map((field, index) => (
            <div
              key={field.id}
              className={`grid lg:grid-cols-6 md:grid-cols-3 gap-3 p-4 rounded-xl border ${
                isDark ? 'border-gray-800 bg-gray-950/30' : 'border-gray-200 bg-gray-50'
              }`}
            >
              <div>
                <label className="block text-xs mb-1">Account</label>
                <select
                  className="w-full border rounded-lg px-2 py-2 text-sm bg-white text-gray-900"
                  {...register(`lines.${index}.account`, { valueAsNumber: true })}
                >
                  <option value={0}>Select…</option>
                  {accountsList.map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.code} {a.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs mb-1">Currency</label>
                <select
                  className="w-full border rounded-lg px-2 py-2 text-sm bg-white text-gray-900"
                  {...register(`lines.${index}.currency`, { valueAsNumber: true })}
                >
                  <option value={0}>Select…</option>
                  {curList.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.code}
                    </option>
                  ))}
                </select>
              </div>
              <Input label="FX rate" {...register(`lines.${index}.exchange_rate`)} />
              <Input label="Debit" {...register(`lines.${index}.debit`)} />
              <Input label="Credit" {...register(`lines.${index}.credit`)} />
              <div>
                <label className="block text-xs mb-1">Party</label>
                <select className="w-full border rounded-lg px-2 py-2 text-sm bg-white text-gray-900" {...register(`lines.${index}.party`)}>
                  <option value="">—</option>
                  {partyResults.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.code}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs mb-1">Job</label>
                <select className="w-full border rounded-lg px-2 py-2 text-sm bg-white text-gray-900" {...register(`lines.${index}.job`)}>
                  <option value="">—</option>
                  {jobResults.map((j) => (
                    <option key={j.id} value={j.id}>
                      {j.job_no}
                    </option>
                  ))}
                </select>
              </div>
              <div className="flex items-end">
                <Button type="button" variant="secondary" onClick={() => remove(index)} disabled={fields.length <= 1}>
                  Remove
                </Button>
              </div>
            </div>
          ))}
        </div>

        {errors.lines && (
          <p className="text-red-500 text-sm">{errors.lines.message ?? 'Invalid lines.'}</p>
        )}

        {mutation.isError && <p className="text-red-500 text-sm">{formatApiError(mutation.error)}</p>}

        <Button type="submit" isLoading={mutation.isPending}>
          Save draft
        </Button>
      </form>
    </div>
  );
}
