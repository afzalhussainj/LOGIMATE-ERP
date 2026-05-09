import { apiClient } from '@/api/client';
import type { Paginated } from '@/types/foundation';
import type {
  TruckingContainer,
  TruckingDeliveryConfirmation,
  TruckingDriver,
  TruckingReportSummary,
  TruckingTrip,
  TruckingVehicle,
} from '@/types/trucking';

const BASE = '/tenant/trucking';

export const truckingApi = {
  listVehicles: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<TruckingVehicle>>(`${BASE}/vehicles/`, {
      params: { page_size: 500, ...params },
    });
    return data;
  },
  createVehicle: async (payload: Partial<TruckingVehicle>) => {
    const { data } = await apiClient.post<TruckingVehicle>(`${BASE}/vehicles/`, payload);
    return data;
  },

  listDrivers: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<TruckingDriver>>(`${BASE}/drivers/`, {
      params: { page_size: 500, ...params },
    });
    return data;
  },
  createDriver: async (payload: Partial<TruckingDriver>) => {
    const { data } = await apiClient.post<TruckingDriver>(`${BASE}/drivers/`, payload);
    return data;
  },

  listContainers: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<TruckingContainer>>(`${BASE}/containers/`, {
      params: { page_size: 500, ...params },
    });
    return data;
  },
  createContainer: async (payload: Partial<TruckingContainer>) => {
    const { data } = await apiClient.post<TruckingContainer>(`${BASE}/containers/`, payload);
    return data;
  },

  listTrips: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<TruckingTrip>>(`${BASE}/trips/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  getTrip: async (id: number) => {
    const { data } = await apiClient.get<TruckingTrip>(`${BASE}/trips/${id}/`);
    return data;
  },
  createTrip: async (payload: Partial<TruckingTrip>) => {
    const { data } = await apiClient.post<TruckingTrip>(`${BASE}/trips/`, payload);
    return data;
  },
  patchTrip: async (id: number, payload: Partial<TruckingTrip>) => {
    const { data } = await apiClient.patch<TruckingTrip>(`${BASE}/trips/${id}/`, payload);
    return data;
  },
  transitionTrip: async (id: number, payload: { to_status: string; note?: string }) => {
    const { data } = await apiClient.post<TruckingTrip>(`${BASE}/trips/${id}/transition/`, payload);
    return data;
  },

  getDeliveryConfirmation: async (tripId: number) => {
    const { data } = await apiClient.get<TruckingDeliveryConfirmation>(
      `${BASE}/delivery-confirmations/${tripId}/`
    );
    return data;
  },
  createDeliveryConfirmation: async (payload: Partial<TruckingDeliveryConfirmation>) => {
    const { data } = await apiClient.post<TruckingDeliveryConfirmation>(
      `${BASE}/delivery-confirmations/`,
      payload
    );
    return data;
  },
  patchDeliveryConfirmation: async (tripId: number, payload: Partial<TruckingDeliveryConfirmation>) => {
    const { data } = await apiClient.patch<TruckingDeliveryConfirmation>(
      `${BASE}/delivery-confirmations/${tripId}/`,
      payload
    );
    return data;
  },

  reportSummary: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<TruckingReportSummary>(`${BASE}/reports/summary/`, { params });
    return data;
  },

  quickJob: async (payload: { primary_customer: number; branch?: number | null }) => {
    const { data } = await apiClient.post(`${BASE}/quick-job/`, payload);
    return data as { id: number; job_no: string };
  },
};
