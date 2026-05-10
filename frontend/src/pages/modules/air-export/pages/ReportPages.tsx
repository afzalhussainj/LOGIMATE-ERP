import { ReportHubLinks } from '@/components/reporting/ReportHubLinks';
import { ReportsTab } from '@/pages/modules/air-export/tabs/ReportsTab';

export function ShipmentAnalyticsPage() {
  return <ReportsTab />;
}

export function CostAnalysisPage() {
  return (
    <ReportHubLinks
      heading="Cost analysis"
      description="Cost rollups and margin views live in shared reporting and operational finance — not in module-local mock dashboards."
    />
  );
}

export function PerformanceMetricsPage() {
  return (
    <ReportHubLinks
      heading="Performance metrics"
      description="Throughput, aging, and operational KPIs are available from operational reports and the tenant dashboard."
    />
  );
}
