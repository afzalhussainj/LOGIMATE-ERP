import { Link } from 'react-router-dom';
import { useTheme } from '@/hooks/useTheme';

/** Sidebar entry explains job-first workflow; links to Foundation. */
export function ExportJobsHintPage() {
  const { isDark } = useTheme();
  return (
    <div className={`space-y-4 max-w-2xl text-sm ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>
      <h2 className={`text-xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Jobs &amp; MAWB</h2>
      <p>
        Air Export requires a <strong>job</strong> before you can create a MAWB. Use Operations Foundation to create jobs with
        module type <code className="font-mono text-xs">air_export</code> and direction <code className="font-mono text-xs">export</code>.
      </p>
      <ul className="list-disc pl-5 space-y-2">
        <li>Each <strong>HAWB</strong> uses its own job for profitability and documents.</li>
        <li>The <strong>MAWB</strong> links to a master/planning job you choose at registration.</li>
      </ul>
      <div className="flex gap-3 pt-2">
        <Link className="text-emerald-500 hover:underline font-medium" to="/app/foundation/jobs">
          Open job list
        </Link>
        <Link className="text-emerald-500 hover:underline font-medium" to="/app/foundation/jobs/new">
          Create job
        </Link>
      </div>
    </div>
  );
}
