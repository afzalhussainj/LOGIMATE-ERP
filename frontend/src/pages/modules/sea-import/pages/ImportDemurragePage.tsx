import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { seaImportApi } from '@/api/seaImport';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { formatApiError } from '@/utils/apiError';

export function ImportDemurragePage() {
  const { isDark } = useTheme();
  const qc = useQueryClient();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('sea_import.read');
  const canWrite = isTenantOwner || permissions.includes('sea_import.write');

  const [jobId, setJobId] = useState('');
  const [kind, setKind] = useState('demurrage');
  const [freeDays, setFreeDays] = useState('0');
  const [periodStart, setPeriodStart] = useState('');
  const [periodEnd, setPeriodEnd] = useState('');
  const [dailyRate, setDailyRate] = useState('');

  const list = useQuery({
    queryKey: ['sea-import', 'demurrage', jobId],
    queryFn: () => seaImportApi.listDemurrage({ job: jobId || undefined, page_size: 100 }),
    enabled: canRead,
  });

  const create = useMutation({
    mutationFn: () =>
      seaImportApi.createDemurrage({
        kind,
        job: Number(jobId),
        free_days: Number(freeDays || '0'),
        period_start: periodStart,
        period_end: periodEnd,
        daily_rate: dailyRate,
      }),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['sea-import', 'demurrage'] });
    },
  });

  const calc = useMutation({
    mutationFn: (id: number) => seaImportApi.calculateDemurrage(id),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['sea-import', 'demurrage'] });
    },
  });

  if (!canRead) return <EmptyState title="Permission denied" description="No sea import access." />;

  const rows = list.data?.results ?? [];

  return (
    <div className="space-y-8">
      <div>
        <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Demurrage & detention</h2>
        <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          Billable days = inclusive calendar days in period minus free days; amounts use Decimal on the server.
        </p>
      </div>

      {canWrite && (
        <form
          className={`rounded-xl border p-4 space-y-4 max-w-xl ${isDark ? 'border-gray-700' : 'border-gray-200'}`}
          onSubmit={(e) => {
            e.preventDefault();
            create.mutate();
          }}
        >
          <Input label="Job id" value={jobId} onChange={(e) => setJobId(e.target.value)} />
          <div>
            <label className="block text-sm mb-1">Kind</label>
            <select className="w-full border rounded-lg px-3 py-3 bg-white text-gray-900" value={kind} onChange={(e) => setKind(e.target.value)}>
              <option value="demurrage">Demurrage</option>
              <option value="detention">Detention</option>
            </select>
          </div>
          <Input label="Free days" value={freeDays} onChange={(e) => setFreeDays(e.target.value)} />
          <Input label="Period start" type="date" value={periodStart} onChange={(e) => setPeriodStart(e.target.value)} />
          <Input label="Period end" type="date" value={periodEnd} onChange={(e) => setPeriodEnd(e.target.value)} />
          <Input label="Daily rate" value={dailyRate} onChange={(e) => setDailyRate(e.target.value)} placeholder="e.g. 100.0000" />
          {create.isError && <p className="text-red-500 text-xs">{formatApiError(create.error)}</p>}
          <Button type="submit" disabled={create.isPending || !jobId}>
            Save record
          </Button>
        </form>
      )}

      <div>
        <h3 className={`font-semibold mb-3 ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>Records</h3>
        {list.isLoading && <p className="text-sm opacity-70">Loading…</p>}
        {rows.length === 0 && !list.isLoading && <p className={`text-sm ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>No rows.</p>}
        {rows.length > 0 && (
          <div className={`rounded-xl border overflow-hidden ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
            <table className="w-full text-sm">
              <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
                <tr>
                  <th className="text-left px-3 py-2">Job</th>
                  <th className="text-left px-3 py-2">Kind</th>
                  <th className="text-left px-3 py-2">Period</th>
                  <th className="text-right px-3 py-2">Billable</th>
                  <th className="text-right px-3 py-2">Amount</th>
                  <th className="text-right px-3 py-2">Calc</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                    <td className="px-3 py-2">{r.job}</td>
                    <td className="px-3 py-2">{r.kind}</td>
                    <td className="px-3 py-2">
                      {r.period_start} → {r.period_end}
                    </td>
                    <td className="px-3 py-2 text-right">{r.billable_days}</td>
                    <td className="px-3 py-2 text-right font-mono">{r.calculated_amount}</td>
                    <td className="px-3 py-2 text-right">
                      {canWrite && (
                        <button type="button" className="text-sky-500 hover:underline" onClick={() => calc.mutate(r.id)}>
                          Recalculate
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {calc.isError && <p className="text-red-500 text-xs mt-2">{formatApiError(calc.error)}</p>}
      </div>
    </div>
  );
}
