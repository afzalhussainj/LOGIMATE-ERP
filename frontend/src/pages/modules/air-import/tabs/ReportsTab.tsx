import { airImportApi } from '@/api/airImport';
import { ModuleShipmentReportSummary } from '@/components/reporting/ModuleShipmentReportSummary';
import { useAuth } from '@/hooks/useAuth';

export function ReportsTab() {
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('air_import.read');

  return (
    <ModuleShipmentReportSummary
      title="Shipment analytics"
      subtitle="Live MAWB/HAWB totals from your tenant data. Use Reporting for ledger-backed financial views."
      canRead={canRead}
      queryKeyPrefix="air-import"
      fetchMawbCount={() => airImportApi.listMawbs({ page_size: 1 })}
      fetchHawbCount={() => airImportApi.listHawbs({ page_size: 1 })}
    />
  );
}
