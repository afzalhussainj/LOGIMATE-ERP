import { JobProfitabilityCard } from '@/components/opfinance';
import { useTheme } from '@/hooks/useTheme';

export function ProfitabilityPage() {
  const { isDark } = useTheme();

  return (
    <div className="space-y-4">
      <h2 className={`text-xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Job profitability</h2>
      <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
        Totals use posted operational documents in accounting base currency (excluding drafts and cancelled
        invoices).
      </p>
      <JobProfitabilityCard />
    </div>
  );
}
