export type GoodsDeclarationStatus = 'pending' | 'cleared';

export interface ClearanceCostingSummary {
  total_cost: string;
  total_revenue: string;
  margin: string;
}

export interface ClearanceJobSheet {
  id: number;
  job: number;
  job_no: string;
  customer_name?: string;
  branch: number | null;
  job_date: string;
  vessel_place?: string;
  shipper_reference?: string;
  house_reference?: string;
  packages?: number | null;
  weight_kg?: string | null;
  shipment_handled_by?: string;
  salesperson?: number | null;
  costing_summary?: ClearanceCostingSummary;
  created_at?: string;
  updated_at?: string;
}

export interface GoodsDeclarationItem {
  id: number;
  goods_declaration: number;
  description?: string;
  hs_code?: string;
  quantity?: string | null;
  uom?: string;
}

export interface ClearanceStatusRow {
  id: number;
  from_status: string;
  to_status: string;
  changed_by: number | null;
  notes?: string;
  created_at?: string;
}

export interface GoodsDeclaration {
  id: number;
  tenant: number;
  job_sheet: number;
  gd_no: string;
  gd_date: string;
  form_e?: string;
  form_e_date?: string | null;
  commodity?: string;
  container_reference?: string;
  duty_calculation_mode: string;
  duty_amount: string;
  taxes_amount: string;
  other_charges: string;
  status: GoodsDeclarationStatus;
  status_display?: string;
  clearance_reference?: string;
  cleared_at?: string | null;
  cleared_by?: number | null;
  items: GoodsDeclarationItem[];
  status_history: ClearanceStatusRow[];
}

export interface ClearancePaymentChallan {
  id: number;
  goods_declaration: number;
  challan_no: string;
  bank_name?: string;
  payment_date: string;
  amount: string;
}

export type ClearanceCostingKind = 'cost' | 'revenue';

export interface ClearanceCostingLine {
  id: number;
  job_sheet: number;
  goods_declaration?: number | null;
  kind: ClearanceCostingKind;
  description?: string;
  amount: string;
}

export interface DutyTaxOverrideLogRow {
  id: number;
  previous_duty_amount: string;
  previous_taxes_amount: string;
  previous_other_charges: string;
  new_duty_amount: string;
  new_taxes_amount: string;
  new_other_charges: string;
  reason: string;
  authorized_by: number | null;
  created_at?: string;
}

export interface CustomClearanceReportsSummary {
  job_sheet_count: number;
  goods_declaration_count: number;
  pending_goods_declaration_count: number;
  notice?: string;
}
