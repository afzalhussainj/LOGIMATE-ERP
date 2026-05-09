import { useMemo } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { accountsApi } from '@/api/accounts';
import type { GLAccount } from '@/types/accounts';
import { useTheme } from '@/hooks/useTheme';

function groupByParent(rows: GLAccount[]) {
  const m = new Map<number | null, GLAccount[]>();
  for (const a of rows) {
    const p = a.parent ?? null;
    if (!m.has(p)) m.set(p, []);
    m.get(p)!.push(a);
  }
  for (const list of m.values()) list.sort((a, b) => a.code.localeCompare(b.code));
  return m;
}

function TreeRows({
  parentId,
  byParent,
  depth,
  isDark,
}: {
  parentId: number | null;
  byParent: Map<number | null, GLAccount[]>;
  depth: number;
  isDark: boolean;
}) {
  const rows = byParent.get(parentId) ?? [];
  return (
    <>
      {rows.map((a) => (
        <div key={a.id}>
          <div
            className={`flex items-center justify-between gap-4 py-2 px-3 rounded-lg ${
              isDark ? 'hover:bg-gray-800/80' : 'hover:bg-gray-50'
            }`}
            style={{ paddingLeft: `${12 + depth * 20}px` }}
          >
            <div className="min-w-0">
              <span className={`font-mono text-sm ${isDark ? 'text-indigo-300' : 'text-indigo-700'}`}>
                {a.code}
              </span>
              <span className={`ml-2 ${isDark ? 'text-gray-200' : 'text-gray-900'}`}>{a.name}</span>
              <span className={`ml-2 text-xs ${isDark ? 'text-gray-500' : 'text-gray-500'}`}>
                {a.account_type} · {a.currency_code ?? '—'}
                {a.is_locked ? ' · locked' : ''}
              </span>
            </div>
            <Link
              to={`/app/accounts/chart/${a.id}/edit`}
              className={`text-sm shrink-0 ${isDark ? 'text-indigo-400' : 'text-indigo-600'}`}
            >
              Edit
            </Link>
          </div>
          <TreeRows parentId={a.id} byParent={byParent} depth={depth + 1} isDark={isDark} />
        </div>
      ))}
    </>
  );
}

export function ChartOfAccountsPage() {
  const { isDark } = useTheme();
  const q = useQuery({
    queryKey: ['accounts', 'chart'],
    queryFn: () => accountsApi.listChart(),
  });

  const byParent = useMemo(() => {
    if (!q.data?.results) return new Map<number | null, GLAccount[]>();
    return groupByParent(q.data.results);
  }, [q.data?.results]);

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center gap-4 flex-wrap">
        <h2 className={`text-xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
          Chart of accounts
        </h2>
        <Link
          to="/app/accounts/chart/new"
          className={`text-sm font-medium px-4 py-2 rounded-lg ${
            isDark ? 'bg-indigo-600 text-white' : 'bg-indigo-600 text-white'
          }`}
        >
          New account
        </Link>
      </div>

      {q.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>}
      {q.error && (
        <p className="text-red-500 text-sm">Unable to load chart. Configure accounting in Finance settings.</p>
      )}

      {q.data && (
        <div className={`rounded-xl border ${isDark ? 'border-gray-800 bg-gray-950/40' : 'border-gray-200 bg-white'}`}>
          <TreeRows parentId={null} byParent={byParent} depth={0} isDark={isDark} />
        </div>
      )}
    </div>
  );
}
