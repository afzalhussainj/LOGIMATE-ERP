export type AccountType = 'asset' | 'liability' | 'equity' | 'revenue' | 'expense';

export type VoucherType =
  | 'jv'
  | 'bpv'
  | 'brv'
  | 'cpv'
  | 'crv'
  | 'bank_book'
  | 'cash_book';

export type VoucherStatus = 'draft' | 'posted' | 'reversed';

export type ChequeStatus = 'issued' | 'pending' | 'cleared' | 'cancelled';

export interface Paginated<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface GLAccount {
  id: number;
  branch: number | null;
  parent: number | null;
  account_type: AccountType;
  code: string;
  name: string;
  currency: number;
  currency_code?: string;
  report_category: string;
  linked_party: number | null;
  is_active: boolean;
  is_locked: boolean;
  children_count?: number;
}

export interface VoucherLine {
  id?: number;
  line_no?: number;
  account: number;
  account_code?: string;
  party: number | null;
  job: number | null;
  currency: number;
  exchange_rate: string;
  debit: string;
  credit: string;
  amount_base_debit?: string;
  amount_base_credit?: string;
}

export interface Voucher {
  id: number;
  branch: number | null;
  voucher_type: VoucherType;
  voucher_no: string;
  voucher_date: string;
  reference_no: string;
  narration: string;
  status: VoucherStatus;
  status_display?: string;
  reversed_from: number | null;
  posted_at: string | null;
  lines: VoucherLine[];
}

export interface AccountingConfiguration {
  tenant: number;
  base_currency: number;
  base_currency_code?: string;
  transaction_lock_date: string | null;
}

export interface LedgerRow {
  id: number;
  entry_date: string;
  voucher_id: number;
  voucher_no: string;
  account_id: number;
  account_code: string;
  account_name: string;
  party_id: number | null;
  party_name: string | null;
  job_id: number | null;
  job_no: string | null;
  currency_code: string;
  exchange_rate: string;
  debit: string;
  credit: string;
  amount_base_debit: string;
  amount_base_credit: string;
}

export interface TrialBalanceRow {
  account_id: number;
  account_code: string;
  account_name: string;
  debit_total: string;
  credit_total: string;
  balance: string;
}

export interface Cheque {
  id: number;
  cheque_no: string;
  bank_account: number;
  bank_account_code?: string;
  issue_date: string;
  status: ChequeStatus;
  amount: string;
  voucher: number | null;
}
