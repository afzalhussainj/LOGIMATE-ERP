import { apiClient } from '@/api/client';
import type { Paginated } from '@/types/foundation';
import type {
  AirExportCommissionRule,
  AirExportHAWB,
  AirExportMAWB,
  CommissionPreview,
  DocumentPrintResponse,
  ManifestResponse,
} from '@/types/airExport';

const BASE = '/tenant/air-export';

export const airExportApi = {
  listMawbs: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<AirExportMAWB>>(`${BASE}/mawbs/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  getMawb: async (id: number) => {
    const { data } = await apiClient.get<AirExportMAWB>(`${BASE}/mawbs/${id}/`);
    return data;
  },
  createMawb: async (payload: Partial<AirExportMAWB> & { job: number }) => {
    const { data } = await apiClient.post<AirExportMAWB>(`${BASE}/mawbs/`, payload);
    return data;
  },
  updateMawb: async (id: number, payload: Partial<AirExportMAWB>) => {
    const { data } = await apiClient.patch<AirExportMAWB>(`${BASE}/mawbs/${id}/`, payload);
    return data;
  },
  deleteMawb: async (id: number) => {
    await apiClient.delete(`${BASE}/mawbs/${id}/`);
  },
  transitionMawb: async (id: number, status: string, note?: string) => {
    const { data } = await apiClient.post<AirExportMAWB>(`${BASE}/mawbs/${id}/transition/`, {
      status,
      note: note ?? '',
    });
    return data;
  },
  getManifest: async (mawbId: number) => {
    const { data } = await apiClient.get<ManifestResponse>(`${BASE}/mawbs/${mawbId}/manifest/`);
    return data;
  },
  getMawbDocument: async (mawbId: number) => {
    const { data } = await apiClient.get<DocumentPrintResponse>(`${BASE}/mawbs/${mawbId}/documents_mawb/`);
    return data;
  },
  getShipmentDetails: async (mawbId: number) => {
    const { data } = await apiClient.get<DocumentPrintResponse>(
      `${BASE}/mawbs/${mawbId}/documents_shipment_details/`,
    );
    return data;
  },
  getPreAlert: async (mawbId: number) => {
    const { data } = await apiClient.get<DocumentPrintResponse>(`${BASE}/mawbs/${mawbId}/documents_pre_alert/`);
    return data;
  },
  createMasterInvoice: async (
    mawbId: number,
    payload: {
      customer_party: number;
      currency: number;
      exchange_rate: string;
      receivable_account: number;
      document_date: string;
      invoice_kind: string;
      lines: { hawb_id: number; revenue_account: number; description?: string; amount: string }[];
    },
  ) => {
    const { data } = await apiClient.post<{
      master: unknown;
      children: unknown[];
      total_children: string;
      master_line_total: string;
    }>(`${BASE}/mawbs/${mawbId}/create_master_invoice/`, payload);
    return data;
  },

  listHawbs: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<AirExportHAWB>>(`${BASE}/hawbs/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  getHawb: async (id: number) => {
    const { data } = await apiClient.get<AirExportHAWB>(`${BASE}/hawbs/${id}/`);
    return data;
  },
  createHawb: async (payload: Partial<AirExportHAWB> & { mawb: number; job: number; hawb_no: string; consignee: number }) => {
    const { data } = await apiClient.post<AirExportHAWB>(`${BASE}/hawbs/`, payload);
    return data;
  },
  updateHawb: async (id: number, payload: Partial<AirExportHAWB>) => {
    const { data } = await apiClient.patch<AirExportHAWB>(`${BASE}/hawbs/${id}/`, payload);
    return data;
  },
  deleteHawb: async (id: number) => {
    await apiClient.delete(`${BASE}/hawbs/${id}/`);
  },
  transitionHawb: async (id: number, status: string, note?: string) => {
    const { data } = await apiClient.post<AirExportHAWB>(`${BASE}/hawbs/${id}/transition/`, {
      status,
      note: note ?? '',
    });
    return data;
  },
  hawbStatusHistory: async (id: number) => {
    const { data } = await apiClient.get<{ results: unknown[] }>(`${BASE}/hawbs/${id}/status-history/`, {
      params: { page_size: 100 },
    });
    return data;
  },
  getHawbDocument: async (hawbId: number) => {
    const { data } = await apiClient.get<DocumentPrintResponse>(`${BASE}/hawbs/${hawbId}/documents_hawb/`);
    return data;
  },

  listCommissionRules: async () => {
    const { data } = await apiClient.get<Paginated<AirExportCommissionRule>>(`${BASE}/commission-rules/`, {
      params: { page_size: 100 },
    });
    return data;
  },
  createCommissionRule: async (payload: Partial<AirExportCommissionRule>) => {
    const { data } = await apiClient.post<AirExportCommissionRule>(`${BASE}/commission-rules/`, payload);
    return data;
  },
  commissionPreview: async (params: { job: number; rule?: number; air_export_hawb?: number }) => {
    const { data } = await apiClient.get<CommissionPreview>(`${BASE}/commission-preview/`, {
      params: {
        job: params.job,
        rule: params.rule,
        air_export_hawb: params.air_export_hawb,
      },
    });
    return data;
  },
};
