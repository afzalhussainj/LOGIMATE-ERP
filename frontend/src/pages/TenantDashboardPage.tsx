import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { reportingApi } from '@/api/reporting';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { EmptyState } from '@/pages/settings/SettingsShared';

export function TenantDashboardPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const canReport = isTenantOwner || permissions.includes('reporting.read');

  const q = useQuery({
    queryKey: ['reporting', 'dashboard'],
    queryFn: () => reportingApi.dashboardSummary(),
    enabled: canReport,
  });

  if (!canReport) {
    return (
      <EmptyState
        title="Dashboard"
        description="Grant reporting.read (or use tenant owner) to load summary KPIs."
      />
    );
  }

  const d = q.data;

  return (
    <div className="space-y-8">
      <div>
        <h1 className={`text-3xl font-serif ${isDark ? 'text-white' : 'text-gray-900'}`}>Dashboard</h1>
        <p className={`mt-1 text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          Live aggregates from jobs, operational finance, ledger-linked AR/AP, shipments, warehouse, and trucking.
        </p>
      </div>

      {q.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading summary…</p>}
      {q.isError && <p className="text-red-500 text-sm">Could not load dashboard (reporting.read / server).</p>}

      {d && (
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard isDark={isDark} label="Active jobs (open pipeline)" value={String(d.active_jobs)} />
          <StatCard isDark={isDark} label="Draft invoices" value={String(d.pending_invoices)} />
          <StatCard isDark={isDark} label="Draft expenses" value={String(d.pending_expenses)} />
          <StatCard isDark={isDark} label="Outstanding AR (ledger)" value={d.outstanding_receivables} accent />
          <StatCard isDark={isDark} label="Outstanding AP (ledger)" value={d.outstanding_payables} accent />
          <StatCard
            isDark={isDark}
            label="Gross profit (all posted ops)"
            value={d.profitability_all_jobs.gross_profit}
            sub={d.profitability_all_jobs.base_currency_code ?? ''}
          />
          <StatCard isDark={isDark} label="Trucking — open late vs plan" value={String(d.trucking.open_late_vs_now)} />
          <StatCard
            isDark={isDark}
            label="Trucking — delivered after planned"
            value={String(d.trucking.delivered_later_than_planned)}
          />
        </div>
      )}

      {d && (
        <div className={`rounded-xl border p-6 ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <h2 className={`text-lg font-semibold mb-4 ${isDark ? 'text-white' : 'text-gray-900'}`}>Profit by module</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className={isDark ? 'text-gray-400' : 'text-gray-600'}>
                <tr>
                  <th className="text-left py-2">Module</th>
                  <th className="text-right py-2">Revenue</th>
                  <th className="text-right py-2">Expense</th>
                  <th className="text-right py-2">Gross profit</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(d.profit_by_module).map(([k, v]) => (
                  <tr key={k} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                    <td className="py-2 font-mono capitalize">{k.replace(/_/g, ' ')}</td>
                    <td className="py-2 text-right font-mono">{v.total_revenue}</td>
                    <td className="py-2 text-right font-mono">{v.total_expense}</td>
                    <td className="py-2 text-right font-mono">{v.gross_profit}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <div className="flex flex-wrap gap-3">
        <Link to="/app/reporting/financial" className="text-indigo-500 hover:underline text-sm font-medium">
          Financial reports →
        </Link>
        <Link to="/app/reporting/operational" className="text-indigo-500 hover:underline text-sm font-medium">
          Operational reports →
        </Link>
        <Link to="/app/reporting/audit" className="text-indigo-500 hover:underline text-sm font-medium">
          Audit & control →
        </Link>
      </div>
    </div>
  );
}

function StatCard({
  label,
  value,
  sub,
  accent,
  isDark,
}: {
  label: string;
  value: string;
  sub?: string;
  accent?: boolean;
  isDark: boolean;
}) {
  return (
    <div
      className={`rounded-xl border p-5 ${
        accent
          ? isDark
            ? 'border-indigo-900/50 bg-indigo-950/30'
            : 'border-indigo-200 bg-indigo-50/60'
          : isDark
            ? 'border-gray-800 bg-gray-900/40'
            : 'border-gray-200 bg-white'
      }`}
    >
      <div className={`text-xs uppercase tracking-wide ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>{label}</div>
      <div className={`text-2xl font-mono mt-1 ${isDark ? 'text-white' : 'text-gray-900'}`}>{value}</div>
      {sub && <div className="text-xs mt-1 text-gray-500">{sub}</div>}
    </div>
  );
}
