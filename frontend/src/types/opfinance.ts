export type OperationalDocStatus = 'draft' | 'posted' | 'cancelled';

export interface ExpenseLine {
  id?: number;
  line_no?: number;
  expense_account: number;
  description?: string;
  amount: string;
  amount_base?: string | null;
  trucking_expense_category?: string;
}

export interface Expense {
  id: number;
  job: number;
  module_type: string;
  branch: number | null;
  vendor_party: number;
  expense_no: string;
  document_date: string;
  vendor_invoice_ref?: string;
  currency: number;
  exchange_rate: string;
  payable_account: number;
  air_import_hawb?: number | null;
  air_export_hawb?: number | null;
  sea_import_hbl?: number | null;
  sea_export_hbl?: number | null;
  clearance_job_sheet?: number | null;
  trucking_trip?: number | null;
  shipment_refs?: Record<string, string>;
  narration?: string;
  status: OperationalDocStatus;
  status_display?: string;
  posted_voucher: number | null;
  lines: ExpenseLine[];
}

export interface InvoiceLine {
  id?: number;
  line_no?: number;
  revenue_account: number;
  description?: string;
  amount: string;
  amount_base?: string | null;
}

export interface Invoice {
  id: number;
  job: number;
  module_type: string;
  branch: number | null;
  customer_party: number;
  invoice_no: string;
  document_date: string;
  invoice_kind: 'local' | 'foreign';
  consolidation_role: 'standalone' | 'master' | 'consolidated_child';
  parent_invoice: number | null;
  currency: number;
  exchange_rate: string;
  receivable_account: number;
  air_import_hawb?: number | null;
  air_export_hawb?: number | null;
  air_export_mawb?: number | null;
  sea_import_hbl?: number | null;
  sea_export_mbl?: number | null;
  sea_export_hbl?: number | null;
  clearance_job_sheet?: number | null;
  trucking_trip?: number | null;
  shipment_refs?: Record<string, string>;
  narration?: string;
  status: OperationalDocStatus;
  status_display?: string;
  posted_voucher: number | null;
  lines: InvoiceLine[];
}

export interface DebitNote {
  id: number;
  job: number;
  module_type: string;
  branch: number | null;
  customer_party: number;
  note_no: string;
  document_date: string;
  currency: number;
  exchange_rate: string;
  receivable_account: number;
  shipment_refs?: Record<string, string>;
  narration?: string;
  status: OperationalDocStatus;
  status_display?: string;
  posted_voucher: number | null;
  lines: InvoiceLine[];
}

export interface CreditNote {
  id: number;
  job: number;
  module_type: string;
  branch: number | null;
  customer_party: number;
  note_no: string;
  document_date: string;
  currency: number;
  exchange_rate: string;
  receivable_account: number;
  shipment_refs?: Record<string, string>;
  narration?: string;
  status: OperationalDocStatus;
  status_display?: string;
  posted_voucher: number | null;
  lines: InvoiceLine[];
}

export interface ProfitabilityReport {
  base_currency_code: string | null;
  job_ids: number[];
  total_revenue: string;
  total_expense: string;
  gross_profit: string;
  profit_margin_pct: number | null;
  detail?: string;
}
