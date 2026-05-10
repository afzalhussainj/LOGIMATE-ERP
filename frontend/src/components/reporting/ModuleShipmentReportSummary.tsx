import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { FileText, Package } from 'lucide-react';
import { useTheme } from '@/hooks/useTheme';
import { EmptyState } from '@/pages/settings/SettingsShared';

type PaginatedCount = { count?: number };

interface Props {
  title: string;
  subtitle: string;
  canRead: boolean;
  queryKeyPrefix: string;
  fetchMawbCount: () => Promise<PaginatedCount>;
  fetchHawbCount: () => Promise<PaginatedCount>;
}

/** Air-style MAWB/HAWB counts from list APIs (total count); links to cross-module reporting. */
export function ModuleShipmentReportSummary({
  title,
  subtitle,
  canRead,
  queryKeyPrefix,
  fetchMawbCount,
  fetchHawbCount,
}: Props) {
  const { isDark } = useTheme();

  const mawbs = useQuery({
    queryKey: [queryKeyPrefix, 'mawbs-count'],
    queryFn: fetchMawbCount,
    enabled: canRead,
  });
  const hawbs = useQuery({
    queryKey: [queryKeyPrefix, 'hawbs-count'],
    queryFn: fetchHawbCount,
    enabled: canRead,
  });

  if (!canRead) {
    return <EmptyState title="Permission denied" description="You need read access for this module." />;
  }

  const loading = mawbs.isLoading || hawbs.isLoading;
  const err = mawbs.isError || hawbs.isError;

  return (
    <div className="space-y-8">
      <div>
        <h2 className={`text-2xl font-semibold mb-2 ${isDark ? 'text-white' : 'text-gray-900'}`}>{title}</h2>
        <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>{subtitle}</p>
      </div>

      {loading && <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>Loading counts…</p>}
      {err && <p className="text-red-500 text-sm">Could not load shipment statistics.</p>}

      {!loading && !err && (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div
              className={`rounded-lg p-6 border ${isDark ? 'border-gray-700 bg-gray-800/40' : 'border-gray-200 bg-white'}`}
            >
              <div className="flex items-center gap-2 mb-2">
                <Package className={isDark ? 'text-blue-400' : 'text-blue-600'} />
                <span className={`font-medium ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>MAWBs</span>
              </div>
              <p className={`text-3xl font-mono ${isDark ? 'text-white' : 'text-gray-900'}`}>
                {mawbs.data?.count ?? '—'}
              </p>
            </div>
            <div
              className={`rounded-lg p-6 border ${isDark ? 'border-gray-700 bg-gray-800/40' : 'border-gray-200 bg-white'}`}
            >
              <div className="flex items-center gap-2 mb-2">
                <FileText className={isDark ? 'text-emerald-400' : 'text-emerald-600'} />
                <span className={`font-medium ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>HAWBs</span>
              </div>
              <p className={`text-3xl font-mono ${isDark ? 'text-white' : 'text-gray-900'}`}>
                {hawbs.data?.count ?? '—'}
              </p>
            </div>
          </div>
          {(mawbs.data?.count === 0 || hawbs.data?.count === 0) && (
            <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
              Zero rows in one or both lists — create MAWB/HAWB records to populate analytics.
            </p>
          )}
        </>
      )}

      <div
        className={`rounded-lg border p-6 ${isDark ? 'border-gray-700 bg-gray-900/50' : 'border-gray-200 bg-gray-50'}`}
      >
        <p className={`text-sm mb-4 ${isDark ? 'text-gray-300' : 'text-gray-700'}`}>
          Advanced operational and financial reports use shared APIs under Reporting and Operational finance (no mock data).
        </p>
        <div className="flex flex-wrap gap-4">
          <Link to="/app/reporting/operational" className="text-indigo-500 hover:underline text-sm font-medium">
            Operational reports →
          </Link>
          <Link to="/app/reporting/financial" className="text-indigo-500 hover:underline text-sm font-medium">
            Financial reports →
          </Link>
          <Link to="/app/opfinance/profitability" className="text-indigo-500 hover:underline text-sm font-medium">
            Job profitability →
          </Link>
          <Link to="/app/dashboard" className="text-indigo-500 hover:underline text-sm font-medium">
            Tenant dashboard →
          </Link>
        </div>
      </div>
    </div>
  );
}
