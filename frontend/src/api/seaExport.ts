import { apiClient } from '@/api/client';
import type { Paginated } from '@/types/foundation';
import type {
  SeaExportBooking,
  SeaExportContainer,
  SeaExportDocumentHtmlResponse,
  SeaExportHBL,
  SeaExportLoadPlan,
  SeaExportLoadPlanLine,
  SeaExportMasterInvoiceResponse,
  SeaExportMBL,
  SeaExportPort,
  SeaExportReportsSummary,
  SeaExportVessel,
} from '@/types/seaExport';

const BASE = '/tenant/sea-export';

export const seaExportApi = {
  reportsSummary: async () => {
    const { data } = await apiClient.get<SeaExportReportsSummary>(`${BASE}/reports/summary/`);
    return data;
  },

  listBookings: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<SeaExportBooking>>(`${BASE}/bookings/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  getBooking: async (id: number) => {
    const { data } = await apiClient.get<SeaExportBooking>(`${BASE}/bookings/${id}/`);
    return data;
  },
  createBooking: async (
    payload: Partial<SeaExportBooking> & {
      booking_date: string;
      customer: number;
      shipper: number;
      pol: number;
      pod: number;
    },
  ) => {
    const { data } = await apiClient.post<SeaExportBooking>(`${BASE}/bookings/`, payload);
    return data;
  },
  updateBooking: async (id: number, payload: Partial<SeaExportBooking>) => {
    const { data } = await apiClient.patch<SeaExportBooking>(`${BASE}/bookings/${id}/`, payload);
    return data;
  },
  transitionBooking: async (id: number, status: string) => {
    const { data } = await apiClient.post<SeaExportBooking>(`${BASE}/bookings/${id}/transition/`, { status });
    return data;
  },
  documentsBookingConfirmation: async (id: number) => {
    const { data } = await apiClient.get<SeaExportDocumentHtmlResponse>(
      `${BASE}/bookings/${id}/documents_booking_confirmation/`,
    );
    return data;
  },

  listPorts: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<SeaExportPort>>(`${BASE}/ports/`, {
      params: { page_size: 200, ...params },
    });
    return data;
  },
  createPort: async (payload: Partial<SeaExportPort> & { code: string; name: string }) => {
    const { data } = await apiClient.post<SeaExportPort>(`${BASE}/ports/`, payload);
    return data;
  },

  listVessels: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<SeaExportVessel>>(`${BASE}/vessels/`, {
      params: { page_size: 200, ...params },
    });
    return data;
  },
  createVessel: async (payload: Partial<SeaExportVessel> & { name: string }) => {
    const { data } = await apiClient.post<SeaExportVessel>(`${BASE}/vessels/`, payload);
    return data;
  },

  listMbls: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<SeaExportMBL>>(`${BASE}/mbls/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  getMbl: async (id: number) => {
    const { data } = await apiClient.get<SeaExportMBL>(`${BASE}/mbls/${id}/`);
    return data;
  },
  createMbl: async (
    payload: Partial<SeaExportMBL> & {
      job: number;
      booking: number;
      mbl_no: string;
    },
  ) => {
    const { data } = await apiClient.post<SeaExportMBL>(`${BASE}/mbls/`, payload);
    return data;
  },
  updateMbl: async (id: number, payload: Partial<SeaExportMBL>) => {
    const { data } = await apiClient.patch<SeaExportMBL>(`${BASE}/mbls/${id}/`, payload);
    return data;
  },
  documentsBlPrint: async (id: number) => {
    const { data } = await apiClient.get<SeaExportDocumentHtmlResponse>(`${BASE}/mbls/${id}/documents_bl_print/`);
    return data;
  },
  documentsManifest: async (id: number) => {
    const { data } = await apiClient.get<SeaExportDocumentHtmlResponse>(`${BASE}/mbls/${id}/documents_manifest/`);
    return data;
  },
  createMasterInvoice: async (
    mblId: number,
    payload: {
      customer_party: number;
      currency: number;
      exchange_rate: string;
      receivable_account: number;
      document_date: string;
      invoice_kind: string;
      lines: { hbl_id: number; revenue_account: number; description?: string; amount: string }[];
    },
  ) => {
    const { data } = await apiClient.post<SeaExportMasterInvoiceResponse>(
      `${BASE}/mbls/${mblId}/create_master_invoice/`,
      payload,
    );
    return data;
  },

  listHbls: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<SeaExportHBL>>(`${BASE}/hbls/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  getHbl: async (id: number) => {
    const { data } = await apiClient.get<SeaExportHBL>(`${BASE}/hbls/${id}/`);
    return data;
  },
  createHbl: async (
    payload: Partial<SeaExportHBL> & {
      mbl: number;
      hbl_no: string;
      shipper: number;
      consignee: number;
      cbm: string;
    },
  ) => {
    const { data } = await apiClient.post<SeaExportHBL>(`${BASE}/hbls/`, payload);
    return data;
  },
  updateHbl: async (id: number, payload: Partial<SeaExportHBL>) => {
    const { data } = await apiClient.patch<SeaExportHBL>(`${BASE}/hbls/${id}/`, payload);
    return data;
  },
  documentsShipmentDetails: async (id: number) => {
    const { data } = await apiClient.get<SeaExportDocumentHtmlResponse>(
      `${BASE}/hbls/${id}/documents_shipment_details/`,
    );
    return data;
  },

  listContainers: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<SeaExportContainer>>(`${BASE}/containers/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  getContainer: async (id: number) => {
    const { data } = await apiClient.get<SeaExportContainer>(`${BASE}/containers/${id}/`);
    return data;
  },
  createContainer: async (
    payload: Partial<SeaExportContainer> & { hbl: number; container_no: string; size_ft: 20 | 40 },
  ) => {
    const { data } = await apiClient.post<SeaExportContainer>(`${BASE}/containers/`, payload);
    return data;
  },
  transitionContainer: async (id: number, status: string) => {
    const { data } = await apiClient.post<SeaExportContainer>(`${BASE}/containers/${id}/transition/`, { status });
    return data;
  },

  listLoadPlans: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<SeaExportLoadPlan>>(`${BASE}/load-plans/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  getLoadPlan: async (id: number) => {
    const { data } = await apiClient.get<SeaExportLoadPlan>(`${BASE}/load-plans/${id}/`);
    return data;
  },
  createLoadPlan: async (payload: Partial<SeaExportLoadPlan>) => {
    const { data } = await apiClient.post<SeaExportLoadPlan>(`${BASE}/load-plans/`, payload);
    return data;
  },
  updateLoadPlan: async (id: number, payload: Partial<SeaExportLoadPlan>) => {
    const { data } = await apiClient.patch<SeaExportLoadPlan>(`${BASE}/load-plans/${id}/`, payload);
    return data;
  },

  listLoadPlanLines: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<SeaExportLoadPlanLine>>(`${BASE}/load-plan-lines/`, {
      params: { page_size: 500, ...params },
    });
    return data;
  },
  createLoadPlanLine: async (payload: Partial<SeaExportLoadPlanLine> & { load_plan: number; container: number }) => {
    const { data } = await apiClient.post<SeaExportLoadPlanLine>(`${BASE}/load-plan-lines/`, payload);
    return data;
  },
  updateLoadPlanLine: async (id: number, payload: Partial<SeaExportLoadPlanLine>) => {
    const { data } = await apiClient.patch<SeaExportLoadPlanLine>(`${BASE}/load-plan-lines/${id}/`, payload);
    return data;
  },
  deleteLoadPlanLine: async (id: number) => {
    await apiClient.delete(`${BASE}/load-plan-lines/${id}/`);
  },
};
