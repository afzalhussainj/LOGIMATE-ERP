import { Link } from 'react-router-dom';
import { useTheme } from '@/hooks/useTheme';

export function SeaImportJobsHintPage() {
  const { isDark } = useTheme();
  return (
    <div className="space-y-4 max-w-xl">
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Jobs & bookings</h2>
      <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
        Each <strong>sea import booking</strong> creates exactly one foundation job automatically with module type{' '}
        <code className="text-xs">sea_import</code>. Use booking workflow stages for operational checkpoints (MBL entry,
        HBL entry).
      </p>
      <Link className={`text-sm font-medium underline ${isDark ? 'text-sky-400' : 'text-sky-700'}`} to="/app/foundation/jobs">
        Open jobs (Foundation)
      </Link>
    </div>
  );
}
