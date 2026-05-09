import { useQuery } from '@tanstack/react-query';
import { customClearanceApi } from '@/api/customClearance';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';

export function ClearanceDashboardPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('custom_clearance.read');

  const q = useQuery({
    queryKey: ['custom-clearance', 'summary'],
    queryFn: () => customClearanceApi.reportsSummary(),
    enabled: canRead,
  });

  if (!canRead) return <EmptyState title="Permission denied" description="No custom clearance access." />;

  return (
    <div className="space-y-6">
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Overview</h2>
      {q.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>}
      {q.error && <p className="text-red-500 text-sm">Failed to load summary.</p>}
      {q.data && (
        <div className={`rounded-xl border p-6 space-y-4 ${isDark ? 'border-gray-700 bg-gray-900/40' : 'border-gray-200'}`}>
          <div className="grid sm:grid-cols-3 gap-4 text-sm">
            <div>
              <div className="text-xs uppercase opacity-70">Job sheets</div>
              <div className="text-2xl font-semibold tabular-nums">{q.data.job_sheet_count}</div>
            </div>
            <div>
              <div className="text-xs uppercase opacity-70">Goods declarations</div>
              <div className="text-2xl font-semibold tabular-nums">{q.data.goods_declaration_count}</div>
            </div>
            <div>
              <div className="text-xs uppercase opacity-70">Pending GD</div>
              <div className="text-2xl font-semibold tabular-nums">{q.data.pending_goods_declaration_count}</div>
            </div>
          </div>
          {q.data.notice && (
            <p className={`text-xs ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>{q.data.notice}</p>
          )}
        </div>
      )}
    </div>
  );
}
