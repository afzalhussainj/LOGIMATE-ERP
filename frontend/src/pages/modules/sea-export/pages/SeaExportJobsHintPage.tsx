import { Link } from 'react-router-dom';
import { useTheme } from '@/hooks/useTheme';

export function SeaExportJobsHintPage() {
  const { isDark } = useTheme();
  return (
    <div className="space-y-4 max-w-xl">
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Jobs & bookings</h2>
      <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
        Each <strong>sea export booking</strong> creates exactly one foundation job with module type{' '}
        <code className="text-xs">sea_export</code>. Additional jobs are created per HBL for finance granularity. Load-plan
        allocation is data-driven today with an extension point for visual stowage later.
      </p>
      <Link className={`text-sm font-medium underline ${isDark ? 'text-sky-400' : 'text-sky-700'}`} to="/app/foundation/jobs">
        Open jobs (Foundation)
      </Link>
    </div>
  );
}
