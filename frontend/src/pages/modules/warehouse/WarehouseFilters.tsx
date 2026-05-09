import { Input } from '@/components/ui/Input';

interface JobLite {
  id: number;
  job_no: string;
}

interface LocLite {
  id: number;
  location_code: string;
}

interface Props {
  jobs: JobLite[];
  locations: LocLite[];
  items?: { id: number; description: string }[];
  jobId: string;
  locationId: string;
  itemId?: string;
  dateFrom: string;
  dateTo: string;
  onJobChange: (v: string) => void;
  onLocationChange: (v: string) => void;
  onItemChange?: (v: string) => void;
  onDateFromChange: (v: string) => void;
  onDateToChange: (v: string) => void;
  showItem?: boolean;
}

export function WarehouseFilters({
  jobs,
  locations,
  items = [],
  jobId,
  locationId,
  itemId = '',
  dateFrom,
  dateTo,
  onJobChange,
  onLocationChange,
  onItemChange,
  onDateFromChange,
  onDateToChange,
  showItem = false,
}: Props) {
  return (
    <div className="flex flex-wrap gap-3 items-end">
      <label className="flex flex-col gap-1 text-xs font-medium text-gray-600 dark:text-gray-400">
        Job
        <select
          className="rounded-lg border border-gray-300 dark:border-gray-700 bg-white dark:bg-gray-950 px-2 py-2 text-sm min-w-[160px]"
          value={jobId}
          onChange={(e) => onJobChange(e.target.value)}
        >
          <option value="">All warehouse jobs</option>
          {jobs.map((j) => (
            <option key={j.id} value={j.id}>
              {j.job_no}
            </option>
          ))}
        </select>
      </label>
      <label className="flex flex-col gap-1 text-xs font-medium text-gray-600 dark:text-gray-400">
        Location
        <select
          className="rounded-lg border border-gray-300 dark:border-gray-700 bg-white dark:bg-gray-950 px-2 py-2 text-sm min-w-[140px]"
          value={locationId}
          onChange={(e) => onLocationChange(e.target.value)}
        >
          <option value="">All</option>
          {locations.map((l) => (
            <option key={l.id} value={l.id}>
              {l.location_code}
            </option>
          ))}
        </select>
      </label>
      {showItem && onItemChange && (
        <label className="flex flex-col gap-1 text-xs font-medium text-gray-600 dark:text-gray-400">
          Item
          <select
            className="rounded-lg border border-gray-300 dark:border-gray-700 bg-white dark:bg-gray-950 px-2 py-2 text-sm min-w-[180px]"
            value={itemId}
            onChange={(e) => onItemChange(e.target.value)}
            disabled={!jobId}
          >
            <option value="">{jobId ? 'All items' : 'Select job first'}</option>
            {items.map((it) => (
              <option key={it.id} value={it.id}>
                {it.description}
              </option>
            ))}
          </select>
        </label>
      )}
      <label className="flex flex-col gap-1 text-xs font-medium text-gray-600 dark:text-gray-400">
        From
        <Input type="date" value={dateFrom} onChange={(e) => onDateFromChange(e.target.value)} />
      </label>
      <label className="flex flex-col gap-1 text-xs font-medium text-gray-600 dark:text-gray-400">
        To
        <Input type="date" value={dateTo} onChange={(e) => onDateToChange(e.target.value)} />
      </label>
    </div>
  );
}
