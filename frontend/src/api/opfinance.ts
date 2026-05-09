import { apiClient } from '@/api/client';
import type { Paginated } from '@/types/accounts';
import type { CreditNote, DebitNote, Expense, Invoice, ProfitabilityReport } from '@/types/opfinance';

const BASE = '/tenant/opfinance';

export const opfinanceApi = {
  listExpenses: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<Expense>>(`${BASE}/expenses/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  getExpense: async (id: number) => {
    const { data } = await apiClient.get<Expense>(`${BASE}/expenses/${id}/`);
    return data;
  },
  createExpense: async (payload: Partial<Expense> & { lines: Expense['lines'] }) => {
    const { data } = await apiClient.post<Expense>(`${BASE}/expenses/`, payload);
    return data;
  },
  updateExpense: async (id: number, payload: Partial<Expense> & { lines?: Expense['lines'] }) => {
    const { data } = await apiClient.patch<Expense>(`${BASE}/expenses/${id}/`, payload);
    return data;
  },
  deleteExpense: async (id: number) => {
    await apiClient.delete(`${BASE}/expenses/${id}/`);
  },
  postExpense: async (id: number) => {
    const { data } = await apiClient.post<Expense>(`${BASE}/expenses/${id}/post/`);
    return data;
  },
  cancelExpense: async (id: number) => {
    const { data } = await apiClient.post<Expense>(`${BASE}/expenses/${id}/cancel/`, { confirm: true });
    return data;
  },

  listInvoices: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<Invoice>>(`${BASE}/invoices/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  getInvoice: async (id: number) => {
    const { data } = await apiClient.get<Invoice>(`${BASE}/invoices/${id}/`);
    return data;
  },
  createInvoice: async (payload: Partial<Invoice> & { lines: Invoice['lines'] }) => {
    const { data } = await apiClient.post<Invoice>(`${BASE}/invoices/`, payload);
    return data;
  },
  updateInvoice: async (id: number, payload: Partial<Invoice> & { lines?: Invoice['lines'] }) => {
    const { data } = await apiClient.patch<Invoice>(`${BASE}/invoices/${id}/`, payload);
    return data;
  },
  deleteInvoice: async (id: number) => {
    await apiClient.delete(`${BASE}/invoices/${id}/`);
  },
  postInvoice: async (id: number) => {
    const { data } = await apiClient.post<Invoice>(`${BASE}/invoices/${id}/post/`);
    return data;
  },
  cancelInvoice: async (id: number) => {
    const { data } = await apiClient.post<Invoice>(`${BASE}/invoices/${id}/cancel/`, { confirm: true });
    return data;
  },

  listDebitNotes: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<DebitNote>>(`${BASE}/debit-notes/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  getDebitNote: async (id: number) => {
    const { data } = await apiClient.get<DebitNote>(`${BASE}/debit-notes/${id}/`);
    return data;
  },
  createDebitNote: async (payload: Partial<DebitNote> & { lines: DebitNote['lines'] }) => {
    const { data } = await apiClient.post<DebitNote>(`${BASE}/debit-notes/`, payload);
    return data;
  },
  updateDebitNote: async (id: number, payload: Partial<DebitNote> & { lines?: DebitNote['lines'] }) => {
    const { data } = await apiClient.patch<DebitNote>(`${BASE}/debit-notes/${id}/`, payload);
    return data;
  },
  deleteDebitNote: async (id: number) => {
    await apiClient.delete(`${BASE}/debit-notes/${id}/`);
  },
  postDebitNote: async (id: number) => {
    const { data } = await apiClient.post<DebitNote>(`${BASE}/debit-notes/${id}/post/`);
    return data;
  },
  cancelDebitNote: async (id: number) => {
    const { data } = await apiClient.post<DebitNote>(`${BASE}/debit-notes/${id}/cancel/`, { confirm: true });
    return data;
  },

  listCreditNotes: async (params?: Record<string, unknown>) => {
    const { data } = await apiClient.get<Paginated<CreditNote>>(`${BASE}/credit-notes/`, {
      params: { page_size: 100, ...params },
    });
    return data;
  },
  getCreditNote: async (id: number) => {
    const { data } = await apiClient.get<CreditNote>(`${BASE}/credit-notes/${id}/`);
    return data;
  },
  createCreditNote: async (payload: Partial<CreditNote> & { lines: CreditNote['lines'] }) => {
    const { data } = await apiClient.post<CreditNote>(`${BASE}/credit-notes/`, payload);
    return data;
  },
  updateCreditNote: async (id: number, payload: Partial<CreditNote> & { lines?: CreditNote['lines'] }) => {
    const { data } = await apiClient.patch<CreditNote>(`${BASE}/credit-notes/${id}/`, payload);
    return data;
  },
  deleteCreditNote: async (id: number) => {
    await apiClient.delete(`${BASE}/credit-notes/${id}/`);
  },
  postCreditNote: async (id: number) => {
    const { data } = await apiClient.post<CreditNote>(`${BASE}/credit-notes/${id}/post/`);
    return data;
  },
  cancelCreditNote: async (id: number) => {
    const { data } = await apiClient.post<CreditNote>(`${BASE}/credit-notes/${id}/cancel/`, { confirm: true });
    return data;
  },

  profitability: async (params: Record<string, string | undefined>) => {
    const { data } = await apiClient.get<ProfitabilityReport>(`${BASE}/profitability/`, { params });
    return data;
  },
};
