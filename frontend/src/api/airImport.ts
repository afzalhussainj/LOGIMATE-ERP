import { apiClient } from '@/api/client';
import type { Paginated } from '@/types/foundation';
import type {
  AirImportAmendment,
  AirImportDeliveryOrder,
  AirImportHAWB,
  AirImportMAWB,
  ManifestResponse,
} from '@/types/airImport';

const BASE = '/tenant/air-import';

export const airImportApi = {
  listMawbs: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<AirImportMAWB>>(`${BASE}/mawbs/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  getMawb: async (id: number) => {
    const { data } = await apiClient.get<AirImportMAWB>(`${BASE}/mawbs/${id}/`);
    return data;
  },
  createMawb: async (payload: Partial<AirImportMAWB>) => {
    const { data } = await apiClient.post<AirImportMAWB>(`${BASE}/mawbs/`, payload);
    return data;
  },
  updateMawb: async (id: number, payload: Partial<AirImportMAWB>) => {
    const { data } = await apiClient.patch<AirImportMAWB>(`${BASE}/mawbs/${id}/`, payload);
    return data;
  },
  deleteMawb: async (id: number) => {
    await apiClient.delete(`${BASE}/mawbs/${id}/`);
  },
  getManifest: async (mawbId: number) => {
    const { data } = await apiClient.get<ManifestResponse>(`${BASE}/mawbs/${mawbId}/manifest/`);
    return data;
  },

  listHawbs: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<AirImportHAWB>>(`${BASE}/hawbs/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  getHawb: async (id: number) => {
    const { data } = await apiClient.get<AirImportHAWB>(`${BASE}/hawbs/${id}/`);
    return data;
  },
  createHawb: async (payload: Partial<AirImportHAWB> & { branch?: number | null }) => {
    const { data } = await apiClient.post<AirImportHAWB>(`${BASE}/hawbs/`, payload);
    return data;
  },
  updateHawb: async (id: number, payload: Partial<AirImportHAWB>) => {
    const { data } = await apiClient.patch<AirImportHAWB>(`${BASE}/hawbs/${id}/`, payload);
    return data;
  },
  deleteHawb: async (id: number) => {
    await apiClient.delete(`${BASE}/hawbs/${id}/`);
  },
  transitionHawb: async (id: number, status: string, note?: string) => {
    const { data } = await apiClient.post<AirImportHAWB>(`${BASE}/hawbs/${id}/transition/`, {
      status,
      note: note ?? '',
    });
    return data;
  },
  hawbStatusHistory: async (id: number) => {
    const { data } = await apiClient.get<Paginated<import('@/types/airImport').AirImportStatusHistoryRow>>(
      `${BASE}/hawbs/${id}/status-history/`,
      { params: { page_size: 100 } }
    );
    return data;
  },
  generateDeliveryOrder: async (hawbId: number, delivery_instructions?: string) => {
    const { data } = await apiClient.post<{
      delivery_order: AirImportDeliveryOrder;
      payload: Record<string, unknown>;
      html: string;
    }>(`${BASE}/hawbs/${hawbId}/generate_delivery_order/`, { delivery_instructions: delivery_instructions ?? '' });
    return data;
  },

  patchDeliveryOrder: async (id: number, payload: Partial<AirImportDeliveryOrder>) => {
    const { data } = await apiClient.patch<AirImportDeliveryOrder>(`${BASE}/delivery-orders/${id}/`, payload);
    return data;
  },
  printDeliveryOrder: async (id: number) => {
    const { data } = await apiClient.get<{ payload: Record<string, unknown>; html: string }>(
      `${BASE}/delivery-orders/${id}/print_payload/`
    );
    return data;
  },

  listAmendments: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<AirImportAmendment>>(`${BASE}/amendments/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  createAmendment: async (payload: Partial<AirImportAmendment>) => {
    const { data } = await apiClient.post<AirImportAmendment>(`${BASE}/amendments/`, payload);
    return data;
  },
  printAmendment: async (id: number) => {
    const { data } = await apiClient.get<{ payload: Record<string, unknown>; html: string }>(
      `${BASE}/amendments/${id}/print_payload/`
    );
    return data;
  },
};
