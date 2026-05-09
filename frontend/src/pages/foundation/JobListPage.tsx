import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { foundationApi } from '@/api/foundation';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';

export function JobListPage() {
  const { isDark } = useTheme();
  const { permissions, isTenantOwner } = useAuth();
  const [search, setSearch] = useState('');

  const canRead = isTenantOwner || permissions.includes('foundation.jobs.read');
  const canWrite = isTenantOwner || permissions.includes('foundation.jobs.write');

  const query = useQuery({
    queryKey: ['foundation', 'jobs', search],
    queryFn: () => foundationApi.listJobs({ search, page_size: 100 }),
    enabled: canRead,
  });

  if (!canRead) {
    return <EmptyState title="Permission denied" description="You do not have permission to view Jobs." />;
  }

  const jobs = query.data?.results ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className={`text-3xl font-serif ${isDark ? 'text-white' : 'text-gray-900'}`}>Jobs</h1>
          <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>Job-centric operational control center.</p>
        </div>
        {canWrite && <Link to="/app/foundation/jobs/new"><Button>Create Job</Button></Link>}
      </div>

      <div className="max-w-md">
        <Input placeholder="Search by Job No / origin / destination" value={search} onChange={(e) => setSearch(e.target.value)} />
      </div>

      {query.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading jobs...</p>}
      {query.isError && <p className="text-red-500">Failed to load jobs.</p>}

      {!query.isLoading && !query.isError && jobs.length === 0 && (
        <EmptyState title="No jobs yet" description="Create a job to connect operations and accounting." />
      )}

      {jobs.length > 0 && (
        <div className={`rounded-xl border overflow-hidden ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <table className="w-full text-sm">
            <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
              <tr>
                <th className="text-left px-4 py-3">Job No</th>
                <th className="text-left px-4 py-3">Module</th>
                <th className="text-left px-4 py-3">Customer</th>
                <th className="text-left px-4 py-3">Status</th>
                <th className="text-right px-4 py-3">View</th>
              </tr>
            </thead>
            <tbody>
              {jobs.map((job) => (
                <tr key={job.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                  <td className="px-4 py-3 font-medium">{job.job_no}</td>
                  <td className="px-4 py-3">{job.module_type_display || job.module_type}</td>
                  <td className="px-4 py-3">{job.primary_customer_name || '-'}</td>
                  <td className="px-4 py-3">{job.status_display || job.status}</td>
                  <td className="px-4 py-3 text-right">
                    <Link to={`/app/foundation/jobs/${job.id}`} className="text-indigo-500 hover:underline">Open</Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
