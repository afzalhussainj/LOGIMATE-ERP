import { apiClient } from '@/api/client';
import type { Paginated } from '@/types/foundation';
import type {
  WarehouseAdjustment,
  WarehouseDamageLoss,
  WarehouseInward,
  WarehouseItem,
  WarehouseLocation,
  WarehouseMovementReport,
  WarehouseMovementRow,
  WarehouseOutward,
  WarehouseStockBalanceRow,
  WarehouseStockReport,
  WarehouseTransfer,
} from '@/types/warehouse';

const BASE = '/tenant/warehouse';

export const warehouseApi = {
  listLocations: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<WarehouseLocation>>(`${BASE}/locations/`, {
      params: { page_size: 500, ...params },
    });
    return data;
  },
  createLocation: async (payload: Partial<WarehouseLocation>) => {
    const { data } = await apiClient.post<WarehouseLocation>(`${BASE}/locations/`, payload);
    return data;
  },
  updateLocation: async (id: number, payload: Partial<WarehouseLocation>) => {
    const { data } = await apiClient.patch<WarehouseLocation>(`${BASE}/locations/${id}/`, payload);
    return data;
  },
  deleteLocation: async (id: number) => {
    await apiClient.delete(`${BASE}/locations/${id}/`);
  },

  listItems: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<WarehouseItem>>(`${BASE}/items/`, {
      params: { page_size: 500, ...params },
    });
    return data;
  },

  quickJob: async (payload: { primary_customer: number; branch?: number | null }) => {
    const { data } = await apiClient.post(`${BASE}/quick-job/`, payload);
    return data as { id: number; job_no: string };
  },

  listInwards: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<WarehouseInward>>(`${BASE}/inwards/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  getInward: async (id: number) => {
    const { data } = await apiClient.get<WarehouseInward>(`${BASE}/inwards/${id}/`);
    return data;
  },
  createInward: async (payload: {
    job: number;
    branch?: number | null;
    bill_reference?: string;
    inward_date: string;
    notes?: string;
    lines: Record<string, unknown>[];
  }) => {
    const { data } = await apiClient.post<WarehouseInward>(`${BASE}/inwards/`, payload);
    return data;
  },
  postInward: async (id: number) => {
    const { data } = await apiClient.post<WarehouseInward>(`${BASE}/inwards/${id}/post_document/`);
    return data;
  },

  listOutwards: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<WarehouseOutward>>(`${BASE}/outwards/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  getOutward: async (id: number) => {
    const { data } = await apiClient.get<WarehouseOutward>(`${BASE}/outwards/${id}/`);
    return data;
  },
  createOutward: async (payload: {
    job: number;
    outward_date: string;
    notes?: string;
    lines: Record<string, unknown>[];
  }) => {
    const { data } = await apiClient.post<WarehouseOutward>(`${BASE}/outwards/`, payload);
    return data;
  },
  postOutward: async (id: number) => {
    const { data } = await apiClient.post<WarehouseOutward>(`${BASE}/outwards/${id}/post_document/`);
    return data;
  },

  listStockBalances: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<WarehouseStockBalanceRow>>(`${BASE}/stock-balances/`, {
      params: { page_size: 500, ...params },
    });
    return data;
  },

  listMovements: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<WarehouseMovementRow>>(`${BASE}/movements/`, {
      params: { page_size: 200, ...params },
    });
    return data;
  },

  listTransfers: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<WarehouseTransfer>>(`${BASE}/transfers/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  createTransfer: async (payload: Partial<WarehouseTransfer>) => {
    const { data } = await apiClient.post<WarehouseTransfer>(`${BASE}/transfers/`, payload);
    return data;
  },

  listDamageLosses: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<WarehouseDamageLoss>>(`${BASE}/damage-losses/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  createDamageLoss: async (payload: Partial<WarehouseDamageLoss>) => {
    const { data } = await apiClient.post<WarehouseDamageLoss>(`${BASE}/damage-losses/`, payload);
    return data;
  },

  listAdjustments: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<WarehouseAdjustment>>(`${BASE}/adjustments/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  createAdjustment: async (payload: Partial<WarehouseAdjustment>) => {
    const { data } = await apiClient.post<WarehouseAdjustment>(`${BASE}/adjustments/`, payload);
    return data;
  },

  stockReport: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<WarehouseStockReport>(`${BASE}/reports/stock/`, { params });
    return data;
  },

  movementReport: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<WarehouseMovementReport>(`${BASE}/reports/movements/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
};
