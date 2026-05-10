import { createBrowserRouter, Navigate, RouterProvider } from 'react-router-dom';
import { useAuthStore } from '@/store/authStore';
import { ROUTES } from '@/utils/constants';
import { ProtectedRoute } from '@/routes/ProtectedRoute';
import { LoginRedirectGuard } from '@/routes/LoginRedirectGuard';
import { LoginPage } from '@/pages/LoginPage';
import { OwnerDashboard } from '@/pages/OwnerDashboard';
import { TenantApp } from '@/pages/TenantApp';
import { AirImportLayout } from '@/pages/modules/air-import/AirImportLayout';
import { AirImportDashboardPage } from '@/pages/modules/air-import/pages/AirImportDashboardPage';
import { MawbListPage } from '@/pages/modules/air-import/pages/MawbListPage';
import { MawbFormPage } from '@/pages/modules/air-import/pages/MawbFormPage';
import { MawbDetailPage } from '@/pages/modules/air-import/pages/MawbDetailPage';
import { HawbListPage } from '@/pages/modules/air-import/pages/HawbListPage';
import { HawbFormPage } from '@/pages/modules/air-import/pages/HawbFormPage';
import { HawbDetailPage } from '@/pages/modules/air-import/pages/HawbDetailPage';
import { ShipmentAnalyticsPage, CostAnalysisPage, PerformanceMetricsPage } from '@/pages/modules/air-import/pages/ReportPages';
import { SystemConfigPage, AuditLogsPage, DataSyncPage } from '@/pages/modules/air-import/pages/MaintenancePages';
import { WorkflowPage, AutomationPage, NotificationsPage } from '@/pages/modules/air-import/pages/ProcessPages';
import { AirExportLayout } from '@/pages/modules/air-export/AirExportLayout';
import { AirExportDashboardPage } from '@/pages/modules/air-export/pages/AirExportDashboardPage';
import { ExportJobsHintPage } from '@/pages/modules/air-export/pages/ExportJobsHintPage';
import { ExportMawbListPage } from '@/pages/modules/air-export/pages/ExportMawbListPage';
import { ExportMawbFormPage } from '@/pages/modules/air-export/pages/ExportMawbFormPage';
import { ExportMawbDetailPage } from '@/pages/modules/air-export/pages/ExportMawbDetailPage';
import { ExportHawbListPage } from '@/pages/modules/air-export/pages/ExportHawbListPage';
import { ExportHawbFormPage } from '@/pages/modules/air-export/pages/ExportHawbFormPage';
import { ExportHawbDetailPage } from '@/pages/modules/air-export/pages/ExportHawbDetailPage';
import { ExportCommissionReportPage } from '@/pages/modules/air-export/pages/ExportCommissionReportPage';
import {
  ShipmentAnalyticsPage as ExportShipmentAnalyticsPage,
  CostAnalysisPage as ExportCostAnalysisPage,
  PerformanceMetricsPage as ExportPerformanceMetricsPage,
} from '@/pages/modules/air-export/pages/ReportPages';
import {
  SystemConfigPage as ExportSystemConfigPage,
  AuditLogsPage as ExportAuditLogsPage,
  DataSyncPage as ExportDataSyncPage,
} from '@/pages/modules/air-export/pages/MaintenancePages';
import {
  WorkflowPage as ExportWorkflowPage,
  AutomationPage as ExportAutomationPage,
  NotificationsPage as ExportNotificationsPage,
} from '@/pages/modules/air-export/pages/ProcessPages';
import { SeaImportLayout } from '@/pages/modules/sea-import/SeaImportLayout';
import { SeaImportDashboardPage } from '@/pages/modules/sea-import/pages/SeaImportDashboardPage';
import { SeaImportJobsHintPage } from '@/pages/modules/sea-import/pages/SeaImportJobsHintPage';
import { ImportBookingListPage } from '@/pages/modules/sea-import/pages/ImportBookingListPage';
import { ImportBookingFormPage } from '@/pages/modules/sea-import/pages/ImportBookingFormPage';
import { ImportBookingDetailPage } from '@/pages/modules/sea-import/pages/ImportBookingDetailPage';
import { ImportMblListPage } from '@/pages/modules/sea-import/pages/ImportMblListPage';
import { ImportMblFormPage } from '@/pages/modules/sea-import/pages/ImportMblFormPage';
import { ImportMblDetailPage } from '@/pages/modules/sea-import/pages/ImportMblDetailPage';
import { ImportHblListPage } from '@/pages/modules/sea-import/pages/ImportHblListPage';
import { ImportHblFormPage } from '@/pages/modules/sea-import/pages/ImportHblFormPage';
import { ImportHblDetailPage } from '@/pages/modules/sea-import/pages/ImportHblDetailPage';
import { ImportContainerListPage } from '@/pages/modules/sea-import/pages/ImportContainerListPage';
import { ImportContainerFormPage } from '@/pages/modules/sea-import/pages/ImportContainerFormPage';
import { ImportContainerDetailPage } from '@/pages/modules/sea-import/pages/ImportContainerDetailPage';
import { ImportDemurragePage } from '@/pages/modules/sea-import/pages/ImportDemurragePage';
import { ImportPortsVesselsPage } from '@/pages/modules/sea-import/pages/ImportPortsVesselsPage';
import {
  SeaImportSummaryReportPage,
  CostAnalysisPage as SeaImportCostAnalysisPage,
  PerformanceMetricsPage as SeaImportPerformanceMetricsPage,
} from '@/pages/modules/sea-import/pages/ReportPages';
import {
  SystemConfigPage as SeaImportSystemConfigPage,
  AuditLogsPage as SeaImportAuditLogsPage,
  DataSyncPage as SeaImportDataSyncPage,
} from '@/pages/modules/sea-import/pages/MaintenancePages';
import {
  WorkflowPage as SeaImportWorkflowPage,
  AutomationPage as SeaImportAutomationPage,
  NotificationsPage as SeaImportNotificationsPage,
} from '@/pages/modules/sea-import/pages/ProcessPages';
import { SeaExportLayout } from '@/pages/modules/sea-export/SeaExportLayout';
import { SeaExportDashboardPage } from '@/pages/modules/sea-export/pages/SeaExportDashboardPage';
import { SeaExportJobsHintPage } from '@/pages/modules/sea-export/pages/SeaExportJobsHintPage';
import { ExportBookingListPage } from '@/pages/modules/sea-export/pages/ExportBookingListPage';
import { ExportBookingFormPage } from '@/pages/modules/sea-export/pages/ExportBookingFormPage';
import { ExportBookingDetailPage } from '@/pages/modules/sea-export/pages/ExportBookingDetailPage';
import { ExportMblListPage } from '@/pages/modules/sea-export/pages/ExportMblListPage';
import { ExportMblFormPage } from '@/pages/modules/sea-export/pages/ExportMblFormPage';
import { ExportMblDetailPage } from '@/pages/modules/sea-export/pages/ExportMblDetailPage';
import { ExportHblListPage } from '@/pages/modules/sea-export/pages/ExportHblListPage';
import { ExportHblFormPage } from '@/pages/modules/sea-export/pages/ExportHblFormPage';
import { ExportHblDetailPage } from '@/pages/modules/sea-export/pages/ExportHblDetailPage';
import { ExportContainerListPage } from '@/pages/modules/sea-export/pages/ExportContainerListPage';
import { ExportContainerFormPage } from '@/pages/modules/sea-export/pages/ExportContainerFormPage';
import { ExportContainerDetailPage } from '@/pages/modules/sea-export/pages/ExportContainerDetailPage';
import { ExportLoadPlanListPage } from '@/pages/modules/sea-export/pages/ExportLoadPlanListPage';
import { ExportLoadPlanFormPage } from '@/pages/modules/sea-export/pages/ExportLoadPlanFormPage';
import { ExportLoadPlanDetailPage } from '@/pages/modules/sea-export/pages/ExportLoadPlanDetailPage';
import { ExportPortsVesselsPage } from '@/pages/modules/sea-export/pages/ExportPortsVesselsPage';
import {
  SeaExportSummaryReportPage,
  SeaExportCostAnalysisPage,
  SeaExportPerformanceMetricsPage,
} from '@/pages/modules/sea-export/pages/ReportPages';
import {
  SeaExportSystemConfigPage,
  SeaExportAuditLogsPage,
  SeaExportDataSyncPage,
} from '@/pages/modules/sea-export/pages/MaintenancePages';
import {
  SeaExportWorkflowPage,
  SeaExportAutomationPage,
  SeaExportNotificationsPage,
} from '@/pages/modules/sea-export/pages/ProcessPages';
import { WarehouseLayout } from '@/pages/modules/warehouse/WarehouseLayout';
import { WarehouseLocationsPage } from '@/pages/modules/warehouse/WarehouseLocationsPage';
import { WarehouseInwardListPage } from '@/pages/modules/warehouse/WarehouseInwardListPage';
import { WarehouseInwardNewPage } from '@/pages/modules/warehouse/WarehouseInwardNewPage';
import { WarehouseInwardDetailPage } from '@/pages/modules/warehouse/WarehouseInwardDetailPage';
import { WarehouseOutwardListPage } from '@/pages/modules/warehouse/WarehouseOutwardListPage';
import { WarehouseOutwardNewPage } from '@/pages/modules/warehouse/WarehouseOutwardNewPage';
import { WarehouseOutwardDetailPage } from '@/pages/modules/warehouse/WarehouseOutwardDetailPage';
import { WarehouseStockPage } from '@/pages/modules/warehouse/WarehouseStockPage';
import { WarehouseMovementsPage } from '@/pages/modules/warehouse/WarehouseMovementsPage';
import { WarehouseDamageLossPage } from '@/pages/modules/warehouse/WarehouseDamageLossPage';
import { WarehouseTransferPage } from '@/pages/modules/warehouse/WarehouseTransferPage';
import { WarehouseAdjustmentPage } from '@/pages/modules/warehouse/WarehouseAdjustmentPage';
import { WarehouseReportsPage } from '@/pages/modules/warehouse/WarehouseReportsPage';
import { TenantDashboardPage } from '@/pages/TenantDashboardPage';
import { ReportingLayout } from '@/pages/reporting/ReportingLayout';
import { FinancialReportsPage } from '@/pages/reporting/FinancialReportsPage';
import { OperationalReportsPage } from '@/pages/reporting/OperationalReportsPage';
import { AuditReportsPage } from '@/pages/reporting/AuditReportsPage';
import { TruckingLayout } from '@/pages/modules/trucking/TruckingLayout';
import { TruckingVehiclesPage } from '@/pages/modules/trucking/TruckingVehiclesPage';
import { TruckingDriversPage } from '@/pages/modules/trucking/TruckingDriversPage';
import { TruckingContainersPage } from '@/pages/modules/trucking/TruckingContainersPage';
import { TruckingTripListPage } from '@/pages/modules/trucking/TruckingTripListPage';
import { TruckingTripNewPage } from '@/pages/modules/trucking/TruckingTripNewPage';
import { TruckingTripDetailPage } from '@/pages/modules/trucking/TruckingTripDetailPage';
import { TruckingReportsPage } from '@/pages/modules/trucking/TruckingReportsPage';
import { CustomClearanceLayout } from '@/pages/modules/custom-clearance/CustomClearanceLayout';
import { ClearanceDashboardPage } from '@/pages/modules/custom-clearance/pages/ClearanceDashboardPage';
import { JobSheetListPage } from '@/pages/modules/custom-clearance/pages/JobSheetListPage';
import { JobSheetFormPage } from '@/pages/modules/custom-clearance/pages/JobSheetFormPage';
import { JobSheetDetailPage } from '@/pages/modules/custom-clearance/pages/JobSheetDetailPage';
import { TenantOwnerOnlyRoute } from '@/routes/TenantOwnerOnlyRoute';
import { SettingsLayout } from '@/pages/settings/SettingsLayout';
import { BrandingSettingsPage } from '@/pages/settings/BrandingSettingsPage';
import { OrganizationSettingsPage } from '@/pages/settings/OrganizationSettingsPage';
import { FinanceSettingsPage } from '@/pages/settings/FinanceSettingsPage';
import { UsersSettingsPage } from '@/pages/settings/UsersSettingsPage';
import { RolesPermissionsSettingsPage } from '@/pages/settings/RolesPermissionsSettingsPage';
import { PartyListPage } from '@/pages/foundation/PartyListPage';
import { PartyFormPage } from '@/pages/foundation/PartyFormPage';
import { JobListPage } from '@/pages/foundation/JobListPage';
import { JobCreatePage } from '@/pages/foundation/JobCreatePage';
import { JobDetailPage } from '@/pages/foundation/JobDetailPage';
import { AccountsLayout } from '@/pages/accounts/AccountsLayout';
import { ChartOfAccountsPage } from '@/pages/accounts/ChartOfAccountsPage';
import { AccountFormPage } from '@/pages/accounts/AccountFormPage';
import { VoucherListPage } from '@/pages/accounts/VoucherListPage';
import { VoucherFormPage } from '@/pages/accounts/VoucherFormPage';
import { VoucherDetailPage } from '@/pages/accounts/VoucherDetailPage';
import { LedgerReportPage } from '@/pages/accounts/LedgerReportPage';
import { TrialBalancePage } from '@/pages/accounts/TrialBalancePage';
import { ChequesPage } from '@/pages/accounts/ChequesPage';
import { OperationalFinanceLayout } from '@/pages/opfinance/OperationalFinanceLayout';
import { ProfitabilityPage } from '@/pages/opfinance/ProfitabilityPage';
import { ExpenseListPage } from '@/pages/opfinance/expenses/ExpenseListPage';
import { ExpenseDetailPage } from '@/pages/opfinance/expenses/ExpenseDetailPage';
import { ExpenseFormPage } from '@/pages/opfinance/expenses/ExpenseFormPage';
import { InvoiceListPage } from '@/pages/opfinance/invoices/InvoiceListPage';
import { InvoiceDetailPage } from '@/pages/opfinance/invoices/InvoiceDetailPage';
import { InvoiceFormPage } from '@/pages/opfinance/invoices/InvoiceFormPage';
import { DebitNoteListPage } from '@/pages/opfinance/debit-notes/DebitNoteListPage';
import { DebitNoteDetailPage } from '@/pages/opfinance/debit-notes/DebitNoteDetailPage';
import { DebitNoteFormPage } from '@/pages/opfinance/debit-notes/DebitNoteFormPage';
import { CreditNoteListPage } from '@/pages/opfinance/credit-notes/CreditNoteListPage';
import { CreditNoteDetailPage } from '@/pages/opfinance/credit-notes/CreditNoteDetailPage';
import { CreditNoteFormPage } from '@/pages/opfinance/credit-notes/CreditNoteFormPage';
import { ChatbotPage } from '@/pages/ChatbotPage';

function RootRedirect() {
  const isInitialized = useAuthStore((s) => s.isInitialized);
  const user = useAuthStore((s) => s.user);

  if (!isInitialized) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#0f172a]">
        <div className="animate-spin h-10 w-10 border-2 border-indigo-400 border-t-transparent rounded-full" />
      </div>
    );
  }

  if (!user) return <Navigate to={ROUTES.LOGIN} replace />;
  if (user.account_type === 'PLATFORM_OWNER') return <Navigate to={ROUTES.OWNER} replace />;
  return <Navigate to={ROUTES.APP} replace />;
}

const router = createBrowserRouter([
  { path: '/', element: <RootRedirect /> },
  {
    path: ROUTES.LOGIN,
    element: (
      <LoginRedirectGuard>
        <LoginPage />
      </LoginRedirectGuard>
    ),
  },
  {
    path: ROUTES.OWNER,
    element: (
      <ProtectedRoute allowOwnerOnly>
        <OwnerDashboard />
      </ProtectedRoute>
    ),
  },
  {
    path: ROUTES.APP,
    element: (
      <ProtectedRoute allowTenantOnly>
        <TenantApp />
      </ProtectedRoute>
    ),
    children: [
      { index: true, element: <Navigate to="dashboard" replace /> },
      { path: 'dashboard', element: <TenantDashboardPage /> },
      {
        path: 'reporting',
        element: <ReportingLayout />,
        children: [
          { index: true, element: <Navigate to="financial" replace /> },
          { path: 'financial', element: <FinancialReportsPage /> },
          { path: 'operational', element: <OperationalReportsPage /> },
          { path: 'audit', element: <AuditReportsPage /> },
        ],
      },
      {
        path: 'air-import',
        element: <AirImportLayout />,
        children: [
          { index: true, element: <Navigate to="dashboard" replace /> },
          { path: 'dashboard', element: <AirImportDashboardPage /> },
          { path: 'operations/mawbs', element: <MawbListPage /> },
          { path: 'operations/mawbs/new', element: <MawbFormPage /> },
          { path: 'operations/mawbs/:id', element: <MawbDetailPage /> },
          { path: 'operations/mawbs/:id/edit', element: <MawbFormPage /> },
          { path: 'operations/hawbs', element: <HawbListPage /> },
          { path: 'operations/hawbs/new', element: <HawbFormPage /> },
          { path: 'operations/hawbs/:id', element: <HawbDetailPage /> },
          { path: 'operations/hawbs/:id/edit', element: <HawbFormPage /> },
          // Reports Tab
          { path: 'reports/shipment-analytics', element: <ShipmentAnalyticsPage /> },
          { path: 'reports/cost-analysis', element: <CostAnalysisPage /> },
          { path: 'reports/performance', element: <PerformanceMetricsPage /> },
          // Maintenance Tab
          { path: 'maintenance/system-config', element: <SystemConfigPage /> },
          { path: 'maintenance/audit-logs', element: <AuditLogsPage /> },
          { path: 'maintenance/data-sync', element: <DataSyncPage /> },
          // Process Tab
          { path: 'process/workflow', element: <WorkflowPage /> },
          { path: 'process/automation', element: <AutomationPage /> },
          { path: 'process/notifications', element: <NotificationsPage /> },
        ],
      },
      {
        path: 'air-export',
        element: <AirExportLayout />,
        children: [
          { index: true, element: <Navigate to="dashboard" replace /> },
          { path: 'dashboard', element: <AirExportDashboardPage /> },
          { path: 'dashboard/jobs-hint', element: <ExportJobsHintPage /> },
          { path: 'operations/mawbs', element: <ExportMawbListPage /> },
          { path: 'operations/mawbs/new', element: <ExportMawbFormPage /> },
          { path: 'operations/mawbs/:id', element: <ExportMawbDetailPage /> },
          { path: 'operations/mawbs/:id/edit', element: <ExportMawbFormPage /> },
          { path: 'operations/hawbs', element: <ExportHawbListPage /> },
          { path: 'operations/hawbs/new', element: <ExportHawbFormPage /> },
          { path: 'operations/hawbs/:id', element: <ExportHawbDetailPage /> },
          { path: 'operations/hawbs/:id/edit', element: <ExportHawbFormPage /> },
          { path: 'reports/shipment-analytics', element: <ExportShipmentAnalyticsPage /> },
          { path: 'reports/commission', element: <ExportCommissionReportPage /> },
          { path: 'reports/cost-analysis', element: <ExportCostAnalysisPage /> },
          { path: 'reports/performance', element: <ExportPerformanceMetricsPage /> },
          { path: 'maintenance/system-config', element: <ExportSystemConfigPage /> },
          { path: 'maintenance/audit-logs', element: <ExportAuditLogsPage /> },
          { path: 'maintenance/data-sync', element: <ExportDataSyncPage /> },
          { path: 'process/workflow', element: <ExportWorkflowPage /> },
          { path: 'process/automation', element: <ExportAutomationPage /> },
          { path: 'process/notifications', element: <ExportNotificationsPage /> },
        ],
      },
      {
        path: 'sea-import',
        element: <SeaImportLayout />,
        children: [
          { index: true, element: <Navigate to="dashboard" replace /> },
          { path: 'dashboard', element: <SeaImportDashboardPage /> },
          { path: 'dashboard/jobs-hint', element: <SeaImportJobsHintPage /> },
          { path: 'operations/bookings', element: <ImportBookingListPage /> },
          { path: 'operations/bookings/new', element: <ImportBookingFormPage /> },
          { path: 'operations/bookings/:id', element: <ImportBookingDetailPage /> },
          { path: 'operations/bookings/:id/edit', element: <ImportBookingFormPage /> },
          { path: 'operations/mbls', element: <ImportMblListPage /> },
          { path: 'operations/mbls/new', element: <ImportMblFormPage /> },
          { path: 'operations/mbls/:id', element: <ImportMblDetailPage /> },
          { path: 'operations/mbls/:id/edit', element: <ImportMblFormPage /> },
          { path: 'operations/hbls', element: <ImportHblListPage /> },
          { path: 'operations/hbls/new', element: <ImportHblFormPage /> },
          { path: 'operations/hbls/:id', element: <ImportHblDetailPage /> },
          { path: 'operations/hbls/:id/edit', element: <ImportHblFormPage /> },
          { path: 'operations/containers', element: <ImportContainerListPage /> },
          { path: 'operations/containers/new', element: <ImportContainerFormPage /> },
          { path: 'operations/containers/:id', element: <ImportContainerDetailPage /> },
          { path: 'operations/demurrage', element: <ImportDemurragePage /> },
          { path: 'operations/ports-vessels', element: <ImportPortsVesselsPage /> },
          { path: 'reports/summary', element: <SeaImportSummaryReportPage /> },
          { path: 'reports/cost-analysis', element: <SeaImportCostAnalysisPage /> },
          { path: 'reports/performance', element: <SeaImportPerformanceMetricsPage /> },
          { path: 'maintenance/system-config', element: <SeaImportSystemConfigPage /> },
          { path: 'maintenance/audit-logs', element: <SeaImportAuditLogsPage /> },
          { path: 'maintenance/data-sync', element: <SeaImportDataSyncPage /> },
          { path: 'process/workflow', element: <SeaImportWorkflowPage /> },
          { path: 'process/automation', element: <SeaImportAutomationPage /> },
          { path: 'process/notifications', element: <SeaImportNotificationsPage /> },
        ],
      },
      {
        path: 'sea-export',
        element: <SeaExportLayout />,
        children: [
          { index: true, element: <Navigate to="dashboard" replace /> },
          { path: 'dashboard', element: <SeaExportDashboardPage /> },
          { path: 'dashboard/jobs-hint', element: <SeaExportJobsHintPage /> },
          { path: 'operations/bookings', element: <ExportBookingListPage /> },
          { path: 'operations/bookings/new', element: <ExportBookingFormPage /> },
          { path: 'operations/bookings/:id', element: <ExportBookingDetailPage /> },
          { path: 'operations/bookings/:id/edit', element: <ExportBookingFormPage /> },
          { path: 'operations/mbls', element: <ExportMblListPage /> },
          { path: 'operations/mbls/new', element: <ExportMblFormPage /> },
          { path: 'operations/mbls/:id', element: <ExportMblDetailPage /> },
          { path: 'operations/mbls/:id/edit', element: <ExportMblFormPage /> },
          { path: 'operations/hbls', element: <ExportHblListPage /> },
          { path: 'operations/hbls/new', element: <ExportHblFormPage /> },
          { path: 'operations/hbls/:id', element: <ExportHblDetailPage /> },
          { path: 'operations/hbls/:id/edit', element: <ExportHblFormPage /> },
          { path: 'operations/containers', element: <ExportContainerListPage /> },
          { path: 'operations/containers/new', element: <ExportContainerFormPage /> },
          { path: 'operations/containers/:id', element: <ExportContainerDetailPage /> },
          { path: 'operations/load-plans', element: <ExportLoadPlanListPage /> },
          { path: 'operations/load-plans/new', element: <ExportLoadPlanFormPage /> },
          { path: 'operations/load-plans/:id', element: <ExportLoadPlanDetailPage /> },
          { path: 'operations/ports-vessels', element: <ExportPortsVesselsPage /> },
          { path: 'reports/summary', element: <SeaExportSummaryReportPage /> },
          { path: 'reports/cost-analysis', element: <SeaExportCostAnalysisPage /> },
          { path: 'reports/performance', element: <SeaExportPerformanceMetricsPage /> },
          { path: 'maintenance/system-config', element: <SeaExportSystemConfigPage /> },
          { path: 'maintenance/audit-logs', element: <SeaExportAuditLogsPage /> },
          { path: 'maintenance/data-sync', element: <SeaExportDataSyncPage /> },
          { path: 'process/workflow', element: <SeaExportWorkflowPage /> },
          { path: 'process/automation', element: <SeaExportAutomationPage /> },
          { path: 'process/notifications', element: <SeaExportNotificationsPage /> },
        ],
      },
      {
        path: 'warehouse',
        element: <WarehouseLayout />,
        children: [
          { index: true, element: <Navigate to="stock" replace /> },
          { path: 'locations', element: <WarehouseLocationsPage /> },
          { path: 'inwards', element: <WarehouseInwardListPage /> },
          { path: 'inwards/new', element: <WarehouseInwardNewPage /> },
          { path: 'inwards/:id', element: <WarehouseInwardDetailPage /> },
          { path: 'outwards', element: <WarehouseOutwardListPage /> },
          { path: 'outwards/new', element: <WarehouseOutwardNewPage /> },
          { path: 'outwards/:id', element: <WarehouseOutwardDetailPage /> },
          { path: 'stock', element: <WarehouseStockPage /> },
          { path: 'movements', element: <WarehouseMovementsPage /> },
          { path: 'damage-loss', element: <WarehouseDamageLossPage /> },
          { path: 'transfers', element: <WarehouseTransferPage /> },
          { path: 'adjustments', element: <WarehouseAdjustmentPage /> },
          { path: 'reports', element: <WarehouseReportsPage /> },
        ],
      },
      {
        path: 'trucking',
        element: <TruckingLayout />,
        children: [
          { index: true, element: <Navigate to="trips" replace /> },
          { path: 'vehicles', element: <TruckingVehiclesPage /> },
          { path: 'drivers', element: <TruckingDriversPage /> },
          { path: 'containers', element: <TruckingContainersPage /> },
          { path: 'trips', element: <TruckingTripListPage /> },
          { path: 'trips/new', element: <TruckingTripNewPage /> },
          { path: 'trips/:id', element: <TruckingTripDetailPage /> },
          { path: 'reports', element: <TruckingReportsPage /> },
        ],
      },
      {
        path: 'custom-clearance',
        element: <CustomClearanceLayout />,
        children: [
          { index: true, element: <Navigate to="dashboard" replace /> },
          { path: 'dashboard', element: <ClearanceDashboardPage /> },
          { path: 'operations/job-sheets', element: <JobSheetListPage /> },
          { path: 'operations/job-sheets/new', element: <JobSheetFormPage /> },
          { path: 'operations/job-sheets/:id', element: <JobSheetDetailPage /> },
        ],
      },
      {
        path: 'foundation/parties',
        element: <PartyListPage />,
      },
      {
        path: 'foundation/parties/new',
        element: <PartyFormPage />,
      },
      {
        path: 'foundation/parties/:id/edit',
        element: <PartyFormPage />,
      },
      {
        path: 'foundation/jobs',
        element: <JobListPage />,
      },
      {
        path: 'foundation/jobs/new',
        element: <JobCreatePage />,
      },
      {
        path: 'foundation/jobs/:id',
        element: <JobDetailPage />,
      },
      {
        path: 'opfinance',
        element: <OperationalFinanceLayout />,
        children: [
          { index: true, element: <Navigate to="expenses" replace /> },
          { path: 'expenses', element: <ExpenseListPage /> },
          { path: 'expenses/new', element: <ExpenseFormPage /> },
          { path: 'expenses/:id', element: <ExpenseDetailPage /> },
          { path: 'expenses/:id/edit', element: <ExpenseFormPage /> },
          { path: 'invoices', element: <InvoiceListPage /> },
          { path: 'invoices/new', element: <InvoiceFormPage /> },
          { path: 'invoices/:id', element: <InvoiceDetailPage /> },
          { path: 'invoices/:id/edit', element: <InvoiceFormPage /> },
          { path: 'debit-notes', element: <DebitNoteListPage /> },
          { path: 'debit-notes/new', element: <DebitNoteFormPage /> },
          { path: 'debit-notes/:id', element: <DebitNoteDetailPage /> },
          { path: 'debit-notes/:id/edit', element: <DebitNoteFormPage /> },
          { path: 'credit-notes', element: <CreditNoteListPage /> },
          { path: 'credit-notes/new', element: <CreditNoteFormPage /> },
          { path: 'credit-notes/:id', element: <CreditNoteDetailPage /> },
          { path: 'credit-notes/:id/edit', element: <CreditNoteFormPage /> },
          { path: 'profitability', element: <ProfitabilityPage /> },
        ],
      },
      {
        path: 'accounts',
        element: <AccountsLayout />,
        children: [
          { index: true, element: <Navigate to="chart" replace /> },
          { path: 'chart', element: <ChartOfAccountsPage /> },
          { path: 'chart/new', element: <AccountFormPage /> },
          { path: 'chart/:id/edit', element: <AccountFormPage /> },
          { path: 'vouchers', element: <VoucherListPage /> },
          { path: 'vouchers/new', element: <VoucherFormPage /> },
          { path: 'vouchers/:id', element: <VoucherDetailPage /> },
          { path: 'vouchers/:id/edit', element: <VoucherFormPage /> },
          { path: 'ledger', element: <LedgerReportPage /> },
          { path: 'trial-balance', element: <TrialBalancePage /> },
          { path: 'cheques', element: <ChequesPage /> },
        ],
      },
      {
        path: 'chatbot',
        element: <ChatbotPage />,
      },
      {
        path: 'settings',
        element: <SettingsLayout />,
        children: [
          { index: true, element: <Navigate to="branding" replace /> },
          { path: 'branding', element: <BrandingSettingsPage /> },
          {
            path: 'organization',
            element: (
              <TenantOwnerOnlyRoute>
                <OrganizationSettingsPage />
              </TenantOwnerOnlyRoute>
            ),
          },
          {
            path: 'finance',
            element: (
              <TenantOwnerOnlyRoute>
                <FinanceSettingsPage />
              </TenantOwnerOnlyRoute>
            ),
          },
          {
            path: 'users',
            element: (
              <TenantOwnerOnlyRoute>
                <UsersSettingsPage />
              </TenantOwnerOnlyRoute>
            ),
          },
          {
            path: 'roles-permissions',
            element: (
              <TenantOwnerOnlyRoute>
                <RolesPermissionsSettingsPage />
              </TenantOwnerOnlyRoute>
            ),
          },
        ],
      },
    ],
  },
  { path: '*', element: <Navigate to="/" replace /> },
]);

export function AppRoutes() {
  return <RouterProvider router={router} />;
}
