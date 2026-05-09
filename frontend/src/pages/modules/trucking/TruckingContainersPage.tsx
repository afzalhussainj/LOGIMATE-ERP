import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { foundationApi } from '@/api/foundation';
import { truckingApi } from '@/api/trucking';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';

export function TruckingContainersPage() {
  const { isDark } = useTheme();
  const qc = useQueryClient();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('trucking.read');
  const canWrite = isTenantOwner || permissions.includes('trucking.write');

  const [jobId, setJobId] = useState('');
  const [cno, setCno] = useState('');

  const jobsQ = useQuery({
    queryKey: ['foundation', 'jobs', 'trucking'],
    queryFn: () => foundationApi.listJobs({ module_type: 'trucking', page_size: 200 }),
    enabled: canRead,
  });

  const q = useQuery({
    queryKey: ['trucking', 'containers'],
    queryFn: () => truckingApi.listContainers(),
    enabled: canRead,
  });

  const mut = useMutation({
    mutationFn: () => truckingApi.createContainer({ job: Number(jobId), container_no: cno.trim().toUpperCase() }),
    onSuccess: async () => {
      setCno('');
      await qc.invalidateQueries({ queryKey: ['trucking', 'containers'] });
    },
  });

  if (!canRead) return <EmptyState title="Permission denied" description="trucking.read required." />;

  const jobs = jobsQ.data?.results ?? [];
  const rows = q.data?.results ?? [];

  return (
    <div className="space-y-6">
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Containers</h2>
      <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
        Every trip references a container row under a trucking job (integration with sea containers is optional).
      </p>
      {canWrite && (
        <form
          className={`rounded-xl border p-4 space-y-3 max-w-xl ${isDark ? 'border-gray-800' : 'border-gray-200'}`}
          onSubmit={(e) => {
            e.preventDefault();
            if (!jobId || !cno.trim()) return;
            mut.mutate();
          }}
        >
          <label className="flex flex-col gap-1 text-sm">
            <span>Job</span>
            <select
              className="rounded-lg border border-gray-300 dark:border-gray-700 bg-white dark:bg-gray-950 px-2 py-2"
              value={jobId}
              onChange={(e) => setJobId(e.target.value)}
            >
              <option value="">Select trucking job</option>
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.job_no}
                </option>
              ))}
            </select>
          </label>
          <Input placeholder="Container no *" value={cno} onChange={(e) => setCno(e.target.value)} />
          <Button type="submit">Register container</Button>
        </form>
      )}
      {rows.length > 0 && (
        <table className={`w-full text-sm rounded-xl border ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <thead className={isDark ? 'bg-gray-900' : 'bg-gray-50'}>
            <tr>
              <th className="text-left px-4 py-2">Container</th>
              <th className="text-left px-4 py-2">Job</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                <td className="px-4 py-2 font-mono">{r.container_no}</td>
                <td className="px-4 py-2">{r.job_no ?? r.job}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
