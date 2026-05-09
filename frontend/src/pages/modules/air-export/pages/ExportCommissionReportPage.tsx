import { useState } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import { airExportApi } from '@/api/airExport';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { formatApiError } from '@/utils/apiError';

export function ExportCommissionReportPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('air_export.read');
  const canWrite = isTenantOwner || permissions.includes('air_export.write');

  const [jobId, setJobId] = useState('');
  const [ruleId, setRuleId] = useState('');
  const [hawbId, setHawbId] = useState('');

  const rules = useQuery({
    queryKey: ['air-export', 'commission-rules'],
    queryFn: () => airExportApi.listCommissionRules(),
    enabled: canRead,
  });

  const previewMut = useMutation({
    mutationFn: async () => {
      const job = Number(jobId);
      if (!Number.isFinite(job) || job <= 0) throw new Error('Enter a valid job id.');
      return airExportApi.commissionPreview({
        job,
        rule: ruleId ? Number(ruleId) : undefined,
        air_export_hawb: hawbId ? Number(hawbId) : undefined,
      });
    },
  });

  const ruleCreateMut = useMutation({
    mutationFn: () =>
      airExportApi.createCommissionRule({
        name: 'Default revenue 5%',
        basis: 'revenue_pct',
        percent_rate: '5',
        is_active: true,
      }),
    onSuccess: async () => rules.refetch(),
  });

  if (!canRead) {
    return <EmptyState title="Permission denied" description="You need air_export.read." />;
  }

  const pv = previewMut.data;

  return (
    <div className="space-y-8 max-w-3xl">
      <div>
        <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Commission preview</h2>
        <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          Based on posted operational profitability for the job (and optional export HAWB scope).
        </p>
      </div>

      <div className="space-y-3">
        <Input label="Job id *" value={jobId} onChange={(e) => setJobId(e.target.value)} placeholder="Foundation job PK" />
        <Input label="Commission rule id (optional)" value={ruleId} onChange={(e) => setRuleId(e.target.value)} />
        <Input label="Air export HAWB id (optional)" value={hawbId} onChange={(e) => setHawbId(e.target.value)} />
        <Button type="button" onClick={() => previewMut.mutate()} isLoading={previewMut.isPending}>
          Calculate
        </Button>
        {previewMut.isError && <p className="text-red-500 text-sm">{formatApiError(previewMut.error)}</p>}
      </div>

      {pv && (
        <dl className={`grid sm:grid-cols-2 gap-3 text-sm rounded-xl border p-4 ${isDark ? 'border-gray-700' : 'border-gray-200'}`}>
          <div>
            <dt className="text-xs uppercase opacity-70">Rule</dt>
            <dd>{pv.rule ? `${pv.rule.name} (${pv.rule.basis})` : '—'}</dd>
          </div>
          <div>
            <dt className="text-xs uppercase opacity-70">Commission</dt>
            <dd className="font-mono">{pv.commission_amount}</dd>
          </div>
          <div>
            <dt className="text-xs uppercase opacity-70">Revenue base</dt>
            <dd className="font-mono">{pv.revenue_base}</dd>
          </div>
          <div>
            <dt className="text-xs uppercase opacity-70">Profit base</dt>
            <dd className="font-mono">{pv.profit_base}</dd>
          </div>
          {pv.detail && (
            <div className="sm:col-span-2">
              <dt className="text-xs uppercase opacity-70">Note</dt>
              <dd>{pv.detail}</dd>
            </div>
          )}
        </dl>
      )}

      <div>
        <div className="flex items-center justify-between mb-3">
          <h3 className={`font-medium ${isDark ? 'text-white' : 'text-gray-900'}`}>Active rules</h3>
          {canWrite && (
            <Button type="button" variant="secondary" isLoading={ruleCreateMut.isPending} onClick={() => ruleCreateMut.mutate()}>
              Seed sample rule (5% revenue)
            </Button>
          )}
        </div>
        <ul className="space-y-2 text-sm">
          {(rules.data?.results ?? []).map((r) => (
            <li key={r.id} className={`rounded border px-3 py-2 ${isDark ? 'border-gray-700' : 'border-gray-200'}`}>
              <span className="font-mono text-xs mr-2">{r.id}</span>
              {r.name} — {r.basis}
              {r.percent_rate != null && ` (${r.percent_rate}%)`}
              {r.fixed_amount != null && ` (fixed ${r.fixed_amount})`}
            </li>
          ))}
        </ul>
        {(rules.data?.results ?? []).length === 0 && !rules.isLoading && (
          <p className={`text-sm opacity-70 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>No rules yet.</p>
        )}
      </div>
    </div>
  );
}
