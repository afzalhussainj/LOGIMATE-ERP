import { apiClient } from '@/api/client';
import type {
  ClearanceCostingLine,
  ClearanceJobSheet,
  ClearancePaymentChallan,
  CustomClearanceReportsSummary,
  DutyTaxOverrideLogRow,
  GoodsDeclaration,
  GoodsDeclarationItem,
} from '@/types/customClearance';
import type { Paginated } from '@/types/foundation';

const BASE = '/tenant/custom-clearance';

export const customClearanceApi = {
  reportsSummary: async () => {
    const { data } = await apiClient.get<CustomClearanceReportsSummary>(`${BASE}/reports/summary/`);
    return data;
  },

  listJobSheets: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<ClearanceJobSheet>>(`${BASE}/job-sheets/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  getJobSheet: async (id: number) => {
    const { data } = await apiClient.get<ClearanceJobSheet>(`${BASE}/job-sheets/${id}/`);
    return data;
  },
  createJobSheet: async (
    payload: Partial<ClearanceJobSheet> & { primary_customer: number; job_date: string }
  ) => {
    const { data } = await apiClient.post<ClearanceJobSheet>(`${BASE}/job-sheets/`, payload);
    return data;
  },
  updateJobSheet: async (id: number, payload: Partial<ClearanceJobSheet>) => {
    const { data } = await apiClient.patch<ClearanceJobSheet>(`${BASE}/job-sheets/${id}/`, payload);
    return data;
  },

  listGoodsDeclarations: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<GoodsDeclaration>>(`${BASE}/goods-declarations/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  getGoodsDeclaration: async (id: number) => {
    const { data } = await apiClient.get<GoodsDeclaration>(`${BASE}/goods-declarations/${id}/`);
    return data;
  },
  createGoodsDeclaration: async (
    payload: Partial<GoodsDeclaration> & { job_sheet: number; gd_no: string; gd_date: string }
  ) => {
    const { data } = await apiClient.post<GoodsDeclaration>(`${BASE}/goods-declarations/`, payload);
    return data;
  },
  updateGoodsDeclaration: async (
    id: number,
    payload: Partial<GoodsDeclaration> & { duty_override_reason?: string }
  ) => {
    const { data } = await apiClient.patch<GoodsDeclaration>(`${BASE}/goods-declarations/${id}/`, payload);
    return data;
  },
  recordCleared: async (id: number, clearance_reference: string) => {
    const { data } = await apiClient.post<GoodsDeclaration>(
      `${BASE}/goods-declarations/${id}/record_cleared/`,
      { clearance_reference }
    );
    return data;
  },
  revertPending: async (id: number, notes?: string) => {
    const { data } = await apiClient.post<GoodsDeclaration>(
      `${BASE}/goods-declarations/${id}/revert_pending/`,
      { notes: notes ?? '' }
    );
    return data;
  },
  dutyOverrideLogs: async (gdId: number) => {
    const { data } = await apiClient.get<DutyTaxOverrideLogRow[]>(
      `${BASE}/goods-declarations/${gdId}/duty_override_logs/`
    );
    return data;
  },

  listGdItems: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<GoodsDeclarationItem>>(`${BASE}/goods-declaration-items/`, {
      params: { page_size: 200, ...params },
    });
    return data;
  },
  createGdItem: async (
    payload: Partial<GoodsDeclarationItem> & { goods_declaration: number }
  ) => {
    const { data } = await apiClient.post<GoodsDeclarationItem>(`${BASE}/goods-declaration-items/`, payload);
    return data;
  },
  deleteGdItem: async (id: number) => {
    await apiClient.delete(`${BASE}/goods-declaration-items/${id}/`);
  },

  listChallans: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<ClearancePaymentChallan>>(`${BASE}/challans/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  createChallan: async (
    payload: Partial<ClearancePaymentChallan> & {
      goods_declaration: number;
      challan_no: string;
      payment_date: string;
      amount: string;
    }
  ) => {
    const { data } = await apiClient.post<ClearancePaymentChallan>(`${BASE}/challans/`, payload);
    return data;
  },

  listCostingLines: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<ClearanceCostingLine>>(`${BASE}/costing-lines/`, {
      params: { page_size: 200, ...params },
    });
    return data;
  },
  createCostingLine: async (
    payload: Partial<ClearanceCostingLine> & {
      job_sheet: number;
      kind: ClearanceCostingLine['kind'];
      amount: string;
    }
  ) => {
    const { data } = await apiClient.post<ClearanceCostingLine>(`${BASE}/costing-lines/`, payload);
    return data;
  },
  deleteCostingLine: async (id: number) => {
    await apiClient.delete(`${BASE}/costing-lines/${id}/`);
  },

  jobSheetReportUrl: (id: number, format: 'json' | 'html') =>
    `${BASE}/job-sheets/${id}/report_job_sheet/?format=${format}`,
  clearanceRecordUrl: (gdId: number, format: 'json' | 'html') =>
    `${BASE}/goods-declarations/${gdId}/report_clearance_record/?format=${format}`,
};
