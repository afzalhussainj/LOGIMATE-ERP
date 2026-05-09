import { useMutation, useQuery } from '@tanstack/react-query';
import { useParams } from 'react-router-dom';
import { foundationApi } from '@/api/foundation';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';

export function JobDetailPage() {
  const { id } = useParams();
  const { isDark } = useTheme();
  const jobId = Number(id);

  const job = useQuery({ queryKey: ['foundation', 'job', jobId], queryFn: () => foundationApi.getJob(jobId), enabled: Number.isFinite(jobId) });
  const profitability = useQuery({ queryKey: ['foundation', 'job', jobId, 'profitability'], queryFn: () => foundationApi.getJobProfitability(jobId), enabled: Number.isFinite(jobId) });

  const transition = useMutation({
    mutationFn: (status: string) => foundationApi.transitionJob(jobId, status),
    onSuccess: async () => {
      await job.refetch();
    },
  });

  if (job.isLoading) return <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading job...</p>;
  if (job.isError || !job.data) return <EmptyState title="Job not found" description="Unable to load this job." />;

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className={`text-3xl font-serif ${isDark ? 'text-white' : 'text-gray-900'}`}>Job {job.data.job_no}</h1>
          <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>{job.data.module_type_display || job.data.module_type} • {job.data.status_display || job.data.status}</p>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={() => transition.mutate('open')} isLoading={transition.isPending}>Open</Button>
          <Button variant="secondary" onClick={() => transition.mutate('in_progress')} isLoading={transition.isPending}>In Progress</Button>
          <Button variant="secondary" onClick={() => transition.mutate('completed')} isLoading={transition.isPending}>Complete</Button>
          <Button variant="secondary" onClick={() => transition.mutate('closed')} isLoading={transition.isPending}>Close</Button>
        </div>
      </div>

      <div className={`rounded-xl border p-5 ${isDark ? 'border-gray-800 bg-gray-950/40' : 'border-gray-200 bg-white'}`}>
        <h2 className={`text-lg font-semibold mb-3 ${isDark ? 'text-white' : 'text-gray-900'}`}>Core details</h2>
        <div className="grid md:grid-cols-2 gap-3 text-sm">
          <p><span className="font-semibold">Customer:</span> {job.data.primary_customer_name || '-'}</p>
          <p><span className="font-semibold">Direction:</span> {job.data.direction}</p>
          <p><span className="font-semibold">Origin:</span> {job.data.origin || '-'}</p>
          <p><span className="font-semibold">Destination:</span> {job.data.destination || '-'}</p>
        </div>
      </div>

      <div className={`rounded-xl border p-5 ${isDark ? 'border-gray-800 bg-gray-950/40' : 'border-gray-200 bg-white'}`}>
        <h2 className={`text-lg font-semibold mb-3 ${isDark ? 'text-white' : 'text-gray-900'}`}>Profitability (placeholder)</h2>
        {profitability.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading profitability...</p>}
        {profitability.data && (
          <div className="grid md:grid-cols-4 gap-3 text-sm">
            <p><span className="font-semibold">Revenue:</span> {profitability.data.revenue}</p>
            <p><span className="font-semibold">Cost:</span> {profitability.data.cost}</p>
            <p><span className="font-semibold">Profit:</span> {profitability.data.profit}</p>
            <p><span className="font-semibold">Currency:</span> {profitability.data.currency || '-'}</p>
          </div>
        )}
      </div>
    </div>
  );
}
