export type PartyRoleKey =
  | 'customer'
  | 'shipper'
  | 'consignee'
  | 'foreign_agent'
  | 'airline'
  | 'shipping_line'
  | 'transporter'
  | 'clearing_agent'
  | 'vendor'
  | 'bank'
  | 'employee';

export type FinancialClassification =
  | 'debtor_local'
  | 'debtor_foreign'
  | 'creditor_local'
  | 'creditor_foreign'
  | 'nvocc_liability'
  | 'clearing_agent_liability'
  | 'none';

export type JobModuleType =
  | 'air_import'
  | 'air_export'
  | 'sea_import'
  | 'sea_export'
  | 'custom_clearance'
  | 'warehouse'
  | 'trucking';

export type TradeDirection = 'import' | 'export';

export type JobStatus = 'draft' | 'open' | 'in_progress' | 'completed' | 'closed' | 'cancelled';

export interface Paginated<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface FoundationCurrency {
  id: number;
  code: string;
  name: string;
  decimal_places: number;
  is_active: boolean;
}

export interface ExchangeRate {
  id: number;
  base_currency: number;
  quote_currency: number;
  base_currency_code: string;
  quote_currency_code: string;
  effective_date: string;
  rate: string;
}

export interface Party {
  id: number;
  branch?: number | null;
  code: string;
  display_name: string;
  legal_name?: string;
  party_role_keys: PartyRoleKey[];
  financial_classification: FinancialClassification;
  currency: number;
  currency_code?: string;
  credit_limit?: string | null;
  email?: string;
  phone?: string;
  address_line1?: string;
  address_line2?: string;
  city?: string;
  country?: string;
  postal_code?: string;
  tax_id?: string;
  registration_number?: string;
  is_active: boolean;
}

export interface Job {
  id: number;
  job_no: string;
  module_type: JobModuleType;
  module_type_display?: string;
  direction: TradeDirection;
  primary_customer: number;
  primary_customer_name?: string;
  shipper?: number | null;
  consignee?: number | null;
  origin?: string;
  destination?: string;
  salesperson?: number | null;
  status: JobStatus;
  status_display?: string;
  opened_at?: string | null;
  closed_at?: string | null;
  created_at?: string;
}

export interface JobProfitability {
  job_id: number;
  job_no: string;
  currency: string | null;
  revenue: string;
  cost: string;
  profit: string;
  margin_pct: string | null;
  detail: string;
}
