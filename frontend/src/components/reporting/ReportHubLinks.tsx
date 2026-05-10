import { Link } from 'react-router-dom';
import { useTheme } from '@/hooks/useTheme';

/** Replaces “coming soon” panels with links to live reporting surfaces. */
export function ReportHubLinks({
  heading,
  description,
}: {
  heading: string;
  description: string;
}) {
  const { isDark } = useTheme();

  return (
    <div className="space-y-4">
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>{heading}</h2>
      <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>{description}</p>
      <div
        className={`rounded-lg border p-6 space-y-3 ${isDark ? 'border-gray-700 bg-gray-900/40' : 'border-gray-200 bg-gray-50'}`}
      >
        <p className={`text-sm ${isDark ? 'text-gray-300' : 'text-gray-700'}`}>
          Use the shared reporting hub and operational finance tools (ledger-backed where applicable).
        </p>
        <ul className={`text-sm space-y-2 list-disc pl-5 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          <li>
            <Link to="/app/reporting/financial" className="text-indigo-500 hover:underline">
              Financial reports
            </Link>{' '}
            — P&amp;L, balance sheet, cash flow, aging, FX review
          </li>
          <li>
            <Link to="/app/reporting/operational" className="text-indigo-500 hover:underline">
              Operational reports
            </Link>{' '}
            — jobs, invoices, shipments, containers, trucking, warehouse
          </li>
          <li>
            <Link to="/app/opfinance/profitability" className="text-indigo-500 hover:underline">
              Job profitability
            </Link>{' '}
            — posted revenue vs expense by job
          </li>
          <li>
            <Link to="/app/accounts/reports/ledger" className="text-indigo-500 hover:underline">
              General ledger
            </Link>{' '}
            — account detail from postings
          </li>
        </ul>
      </div>
    </div>
  );
}
