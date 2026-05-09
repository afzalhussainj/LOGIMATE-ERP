import { apiClient } from '@/api/client';
import type { Paginated } from '@/types/foundation';
import type {
  DeliveryOrderPrintResponse,
  SeaImportBooking,
  SeaImportContainer,
  SeaImportDeliveryOrder,
  SeaImportDemurrage,
  SeaImportHBL,
  SeaImportMBL,
  SeaImportPort,
  SeaImportReportsSummary,
  SeaImportVessel,
} from '@/types/seaImport';

const BASE = '/tenant/sea-import';

export const seaImportApi = {
  reportsSummary: async () => {
    const { data } = await apiClient.get<SeaImportReportsSummary>(`${BASE}/reports/summary/`);
    return data;
  },

  listBookings: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<SeaImportBooking>>(`${BASE}/bookings/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  getBooking: async (id: number) => {
    const { data } = await apiClient.get<SeaImportBooking>(`${BASE}/bookings/${id}/`);
    return data;
  },
  createBooking: async (payload: Partial<SeaImportBooking> & { booking_date: string; customer: number }) => {
    const { data } = await apiClient.post<SeaImportBooking>(`${BASE}/bookings/`, payload);
    return data;
  },
  updateBooking: async (id: number, payload: Partial<SeaImportBooking>) => {
    const { data } = await apiClient.patch<SeaImportBooking>(`${BASE}/bookings/${id}/`, payload);
    return data;
  },
  advanceBookingWorkflow: async (id: number) => {
    const { data } = await apiClient.post<SeaImportBooking>(`${BASE}/bookings/${id}/advance_workflow/`, {});
    return data;
  },

  listPorts: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<SeaImportPort>>(`${BASE}/ports/`, {
      params: { page_size: 200, ...params },
    });
    return data;
  },
  createPort: async (payload: Partial<SeaImportPort> & { code: string; name: string }) => {
    const { data } = await apiClient.post<SeaImportPort>(`${BASE}/ports/`, payload);
    return data;
  },

  listVessels: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<SeaImportVessel>>(`${BASE}/vessels/`, {
      params: { page_size: 200, ...params },
    });
    return data;
  },
  createVessel: async (payload: Partial<SeaImportVessel> & { name: string }) => {
    const { data } = await apiClient.post<SeaImportVessel>(`${BASE}/vessels/`, payload);
    return data;
  },

  listMbls: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<SeaImportMBL>>(`${BASE}/mbls/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  getMbl: async (id: number) => {
    const { data } = await apiClient.get<SeaImportMBL>(`${BASE}/mbls/${id}/`);
    return data;
  },
  createMbl: async (
    payload: Partial<SeaImportMBL> & {
      booking: number;
      mbl_no: string;
      shipping_line: number;
      pol: number;
      pod: number;
    },
  ) => {
    const { data } = await apiClient.post<SeaImportMBL>(`${BASE}/mbls/`, payload);
    return data;
  },
  updateMbl: async (id: number, payload: Partial<SeaImportMBL>) => {
    const { data } = await apiClient.patch<SeaImportMBL>(`${BASE}/mbls/${id}/`, payload);
    return data;
  },

  listHbls: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<SeaImportHBL>>(`${BASE}/hbls/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  getHbl: async (id: number) => {
    const { data } = await apiClient.get<SeaImportHBL>(`${BASE}/hbls/${id}/`);
    return data;
  },
  createHbl: async (
    payload: Partial<SeaImportHBL> & { mbl: number; hbl_no: string; shipper: number; consignee: number },
  ) => {
    const { data } = await apiClient.post<SeaImportHBL>(`${BASE}/hbls/`, payload);
    return data;
  },
  updateHbl: async (id: number, payload: Partial<SeaImportHBL>) => {
    const { data } = await apiClient.patch<SeaImportHBL>(`${BASE}/hbls/${id}/`, payload);
    return data;
  },

  listContainers: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<SeaImportContainer>>(`${BASE}/containers/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  getContainer: async (id: number) => {
    const { data } = await apiClient.get<SeaImportContainer>(`${BASE}/containers/${id}/`);
    return data;
  },
  createContainer: async (
    payload: Partial<SeaImportContainer> & { hbl: number; container_no: string; size_ft: 20 | 40 },
  ) => {
    const { data } = await apiClient.post<SeaImportContainer>(`${BASE}/containers/`, payload);
    return data;
  },
  transitionContainer: async (id: number, status: string, note?: string) => {
    const { data } = await apiClient.post<SeaImportContainer>(`${BASE}/containers/${id}/transition/`, {
      status,
      note: note ?? '',
    });
    return data;
  },
  containerStatusHistory: async (id: number) => {
    const { data } = await apiClient.get<{ id: number; from_status: string; to_status: string; note: string; created_at: string }[]>(
      `${BASE}/containers/${id}/status_history/`,
    );
    return data;
  },

  listDemurrage: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<SeaImportDemurrage>>(`${BASE}/demurrage/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  createDemurrage: async (
    payload: Partial<SeaImportDemurrage> & {
      kind: string;
      job: number;
      period_start: string;
      period_end: string;
      daily_rate: string;
    },
  ) => {
    const { data } = await apiClient.post<SeaImportDemurrage>(`${BASE}/demurrage/`, payload);
    return data;
  },
  calculateDemurrage: async (id: number) => {
    const { data } = await apiClient.post<SeaImportDemurrage>(`${BASE}/demurrage/${id}/calculate/`, {});
    return data;
  },

  listDeliveryOrders: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<SeaImportDeliveryOrder>>(`${BASE}/delivery-orders/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  createDeliveryOrder: async (payload: Partial<SeaImportDeliveryOrder> & { hbl: number }) => {
    const { data } = await apiClient.post<SeaImportDeliveryOrder>(`${BASE}/delivery-orders/`, payload);
    return data;
  },
  issueDeliveryOrder: async (id: number) => {
    const { data } = await apiClient.post<SeaImportDeliveryOrder>(`${BASE}/delivery-orders/${id}/issue/`, {});
    return data;
  },
  printDeliveryOrder: async (id: number) => {
    const { data } = await apiClient.get<DeliveryOrderPrintResponse>(`${BASE}/delivery-orders/${id}/print_html/`);
    return data;
  },
};
