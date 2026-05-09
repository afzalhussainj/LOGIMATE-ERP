import { apiClient } from '@/api/client';
import type { AuditUnifiedRow, ReportingDashboardSummary } from '@/types/reporting';

const BASE = '/tenant/reporting';

export const reportingApi = {
  dashboardSummary: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<ReportingDashboardSummary>(`${BASE}/dashboard/summary/`, { params });
    return data;
  },

  balanceSheet: async (params: Record<string, string>) => {
    const { data } = await apiClient.get(`${BASE}/financial/balance-sheet/`, { params });
    return data as Record<string, unknown>;
  },
  profitLoss: async (params: Record<string, string>) => {
    const { data } = await apiClient.get(`${BASE}/financial/profit-loss/`, { params });
    return data as Record<string, unknown>;
  },
  cashFlow: async (params: Record<string, string>) => {
    const { data } = await apiClient.get(`${BASE}/financial/cash-flow/`, { params });
    return data as Record<string, unknown>;
  },
  outstanding: async (params: Record<string, string>) => {
    const { data } = await apiClient.get(`${BASE}/financial/outstanding/`, { params });
    return data as Record<string, unknown>;
  },
  aging: async (params?: Record<string, string>) => {
    const { data } = await apiClient.get(`${BASE}/financial/aging/`, { params });
    return data as Record<string, unknown>;
  },
  exchangeGainLoss: async (params: Record<string, string>) => {
    const { data } = await apiClient.get(`${BASE}/financial/exchange-gain-loss/`, { params });
    return data as Record<string, unknown>;
  },
  budgetVariance: async () => {
    const { data } = await apiClient.get(`${BASE}/financial/budget-variance/`);
    return data as Record<string, unknown>;
  },

  jobStatus: async (params?: Record<string, string>) => {
    const { data } = await apiClient.get(`${BASE}/operational/job-status/`, { params });
    return data as Record<string, unknown>;
  },
  invoiceHistory: async (params?: Record<string, string>) => {
    const { data } = await apiClient.get(`${BASE}/operational/invoice-history/`, { params });
    return data as Record<string, unknown>;
  },
  shipments: async (params?: Record<string, string>) => {
    const { data } = await apiClient.get(`${BASE}/operational/shipments/`, { params });
    return data as Record<string, unknown>;
  },
  containers: async (params?: Record<string, string>) => {
    const { data } = await apiClient.get(`${BASE}/operational/containers/`, { params });
    return data as Record<string, unknown>;
  },
  trucking: async (params?: Record<string, string>) => {
    const { data } = await apiClient.get(`${BASE}/operational/trucking/`, { params });
    return data as Record<string, unknown>;
  },
  warehouse: async () => {
    const { data } = await apiClient.get(`${BASE}/operational/warehouse/`);
    return data as Record<string, unknown>;
  },

  auditUnified: async (params?: Record<string, string>) => {
    const { data } = await apiClient.get<{ results: AuditUnifiedRow[]; accounting_count: number; tenant_count: number }>(
      `${BASE}/audit/unified/`,
      { params }
    );
    return data;
  },
  unbalancedVouchers: async () => {
    const { data } = await apiClient.get<{ results: Record<string, string>[]; count: number }>(
      `${BASE}/audit/unbalanced-vouchers/`
    );
    return data;
  },
};
