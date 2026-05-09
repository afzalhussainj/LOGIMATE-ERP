import { apiClient } from '@/api/client';
import type {
  ExchangeRate,
  FoundationCurrency,
  Job,
  JobProfitability,
  Paginated,
  Party,
} from '@/types/foundation';

const BASE = '/tenant/foundation';

export const foundationApi = {
  listParties: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<Party>>(`${BASE}/parties/`, { params });
    return data;
  },
  createParty: async (payload: Partial<Party>) => {
    const { data } = await apiClient.post<Party>(`${BASE}/parties/`, payload);
    return data;
  },
  updateParty: async (id: number, payload: Partial<Party>) => {
    const { data } = await apiClient.patch<Party>(`${BASE}/parties/${id}/`, payload);
    return data;
  },
  deleteParty: async (id: number) => {
    await apiClient.delete(`${BASE}/parties/${id}/`);
  },

  listCurrencies: async () => {
    const { data } = await apiClient.get<Paginated<FoundationCurrency>>(`${BASE}/currencies/`, {
      params: { page_size: 500 },
    });
    return data.results;
  },
  listExchangeRates: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<ExchangeRate>>(`${BASE}/exchange-rates/`, { params });
    return data;
  },

  listJobs: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<Job>>(`${BASE}/jobs/`, { params });
    return data;
  },
  getJob: async (id: number) => {
    const { data } = await apiClient.get<Job>(`${BASE}/jobs/${id}/`);
    return data;
  },
  createJob: async (payload: Partial<Job>) => {
    const { data } = await apiClient.post<Job>(`${BASE}/jobs/`, payload);
    return data;
  },
  transitionJob: async (id: number, status: string, note?: string) => {
    const { data } = await apiClient.post<Job>(`${BASE}/jobs/${id}/transition/`, { status, note });
    return data;
  },
  getJobProfitability: async (id: number) => {
    const { data } = await apiClient.get<JobProfitability>(`${BASE}/jobs/${id}/profitability/`);
    return data;
  },
};
