import { apiClient } from '@/api/client';
import type {
  AccountingConfiguration,
  Cheque,
  GLAccount,
  LedgerRow,
  Paginated,
  TrialBalanceRow,
  Voucher,
} from '@/types/accounts';

const BASE = '/tenant/accounts';

export const accountsApi = {
  getConfiguration: async () => {
    const { data } = await apiClient.get<AccountingConfiguration>(`${BASE}/configuration/`);
    return data;
  },

  createConfiguration: async (payload: Pick<AccountingConfiguration, 'base_currency'> & { transaction_lock_date?: string | null }) => {
    const { data } = await apiClient.post<AccountingConfiguration>(`${BASE}/configuration/`, payload);
    return data;
  },

  patchConfiguration: async (payload: Partial<Pick<AccountingConfiguration, 'base_currency' | 'transaction_lock_date'>>) => {
    const { data } = await apiClient.patch<AccountingConfiguration>(`${BASE}/configuration/`, payload);
    return data;
  },

  listChart: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<GLAccount>>(`${BASE}/chart/`, {
      params: { page_size: 500, ...params },
    });
    return data;
  },

  createAccount: async (payload: Partial<GLAccount>) => {
    const { data } = await apiClient.post<GLAccount>(`${BASE}/chart/`, payload);
    return data;
  },

  updateAccount: async (id: number, payload: Partial<GLAccount>) => {
    const { data } = await apiClient.patch<GLAccount>(`${BASE}/chart/${id}/`, payload);
    return data;
  },

  patchAccountMapping: async (id: number, payload: { report_category?: string; linked_party?: number | null }) => {
    const { data } = await apiClient.patch<GLAccount>(`${BASE}/chart/${id}/mapping/`, payload);
    return data;
  },

  listVouchers: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<Voucher>>(`${BASE}/vouchers/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },

  getVoucher: async (id: number) => {
    const { data } = await apiClient.get<Voucher>(`${BASE}/vouchers/${id}/`);
    return data;
  },

  createVoucher: async (payload: Partial<Voucher> & { lines: Voucher['lines'] }) => {
    const { data } = await apiClient.post<Voucher>(`${BASE}/vouchers/`, payload);
    return data;
  },

  updateVoucher: async (id: number, payload: Partial<Voucher> & { lines?: Voucher['lines'] }) => {
    const { data } = await apiClient.patch<Voucher>(`${BASE}/vouchers/${id}/`, payload);
    return data;
  },

  deleteVoucher: async (id: number) => {
    await apiClient.delete(`${BASE}/vouchers/${id}/`);
  },

  postVoucher: async (id: number) => {
    const { data } = await apiClient.post<Voucher>(`${BASE}/vouchers/${id}/post/`);
    return data;
  },

  reverseVoucher: async (id: number, narration?: string) => {
    const { data } = await apiClient.post<Voucher>(`${BASE}/vouchers/${id}/reverse/`, {
      narration: narration ?? '',
    });
    return data;
  },

  ledgerReport: async (params: Record<string, string | number | undefined>) => {
    const { data } = await apiClient.get<{ results: LedgerRow[]; count: number }>(`${BASE}/reports/ledger/`, {
      params,
    });
    return data;
  },

  trialBalance: async (params: Record<string, string | number | undefined>) => {
    const { data } = await apiClient.get<{ results: TrialBalanceRow[]; count: number }>(
      `${BASE}/reports/trial-balance/`,
      { params }
    );
    return data;
  },

  listCheques: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<Cheque>>(`${BASE}/cheques/`, {
      params: { page_size: 200, ...params },
    });
    return data;
  },

  createCheque: async (payload: Partial<Cheque>) => {
    const { data } = await apiClient.post<Cheque>(`${BASE}/cheques/`, payload);
    return data;
  },

  updateCheque: async (id: number, payload: Partial<Cheque>) => {
    const { data } = await apiClient.patch<Cheque>(`${BASE}/cheques/${id}/`, payload);
    return data;
  },
};
