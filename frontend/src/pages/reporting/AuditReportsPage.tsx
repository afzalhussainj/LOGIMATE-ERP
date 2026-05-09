import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { reportingApi } from '@/api/reporting';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import type { AuditUnifiedRow } from '@/types/reporting';

export function AuditReportsPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const can = isTenantOwner || permissions.includes('reporting.read');

  const [df, setDf] = useState('');
  const [dt, setDt] = useState('');
  const [userId, setUserId] = useState('');
  const [moduleName, setModuleName] = useState('');

  const audit = useQuery({
    queryKey: ['reporting', 'audit', df, dt, userId, moduleName],
    queryFn: () =>
      reportingApi.auditUnified({
        ...(df ? { date_from: df } : {}),
        ...(dt ? { date_to: dt } : {}),
        ...(userId ? { user: userId } : {}),
        ...(moduleName ? { module: moduleName } : {}),
        limit: '200',
      }),
    enabled: false,
  });

  const unbal = useQuery({
    queryKey: ['reporting', 'unbalanced'],
    queryFn: () => reportingApi.unbalancedVouchers(),
    enabled: false,
  });

  if (!can) return <EmptyState title="Permission denied" description="reporting.read required." />;

  const rows: AuditUnifiedRow[] = audit.data?.results ?? [];

  return (
    <div className="space-y-10 max-w-6xl">
      <section className={`rounded-xl border p-5 ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
        <h2 className={`text-lg font-semibold mb-4 ${isDark ? 'text-white' : 'text-gray-900'}`}>Unified audit trail</h2>
        <p className={`text-sm mb-4 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          Combines accounting audit events with tenant audit rows (e.g. trucking status changes). Filter by period or user.
        </p>
        <div className="flex flex-wrap gap-4 items-end mb-4">
          <label className="text-xs flex flex-col gap-1">
            From
            <Input type="date" value={df} onChange={(e) => setDf(e.target.value)} />
          </label>
          <label className="text-xs flex flex-col gap-1">
            To
            <Input type="date" value={dt} onChange={(e) => setDt(e.target.value)} />
          </label>
          <label className="text-xs flex flex-col gap-1">
            User id
            <Input value={userId} onChange={(e) => setUserId(e.target.value)} placeholder="optional" />
          </label>
          <label className="text-xs flex flex-col gap-1">
            Module (tenant audit)
            <Input value={moduleName} onChange={(e) => setModuleName(e.target.value)} placeholder="e.g. trucking" />
          </label>
          <Button type="button" variant="secondary" onClick={() => void audit.refetch()} isLoading={audit.isFetching}>
            Run
          </Button>
        </div>

        {audit.isError && <p className="text-red-500 text-sm mb-2">Failed to load audit trail.</p>}

        {rows.length === 0 && !audit.isFetching && audit.data !== undefined && (
          <p className="text-sm text-gray-500">No rows (adjust filters or run events).</p>
        )}

        {rows.length > 0 && (
          <div className={`rounded-lg border overflow-x-auto ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
            <table className="w-full text-xs min-w-[640px]">
              <thead className={isDark ? 'bg-gray-900 text-gray-400' : 'bg-gray-50 text-gray-700'}>
                <tr>
                  <th className="text-left px-3 py-2">When</th>
                  <th className="text-left px-3 py-2">Source</th>
                  <th className="text-left px-3 py-2">Action</th>
                  <th className="text-left px-3 py-2">Detail</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={`${r.source}-${r.id}`} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                    <td className="px-3 py-2 whitespace-nowrap">{r.created_at}</td>
                    <td className="px-3 py-2">{r.source}</td>
                    <td className="px-3 py-2">{r.action}</td>
                    <td className="px-3 py-2 font-mono">
                      {r.summary ||
                        `${r.object_type ?? r.entity_type ?? ''} #${r.object_id ?? r.entity_id ?? ''}`}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className={`rounded-xl border p-5 ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
        <div className="flex justify-between items-start gap-4">
          <div>
            <h2 className={`text-lg font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Unbalanced posted vouchers</h2>
            <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
              Integrity check: ledger debits should equal credits per voucher in base currency.
            </p>
          </div>
          <Button type="button" variant="secondary" onClick={() => void unbal.refetch()} isLoading={unbal.isFetching}>
            Run
          </Button>
        </div>
        {unbal.data && (
          <p className={`mt-4 text-sm ${isDark ? 'text-gray-300' : 'text-gray-800'}`}>
            Found {unbal.data.count} issue(s).
          </p>
        )}
        {unbal.data && unbal.data.count > 0 && (
          <pre className="text-xs mt-2 overflow-x-auto max-h-64 p-3 rounded-lg bg-black/40 text-gray-200">
            {JSON.stringify(unbal.data.results, null, 2)}
          </pre>
        )}
      </section>
    </div>
  );
}
