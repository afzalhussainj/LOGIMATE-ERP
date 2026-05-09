export interface SeaExportBooking {
  id: number;
  branch: number | null;
  booking_no: string;
  booking_date: string;
  customer: number;
  shipper: number;
  job: number;
  job_no?: string;
  pol: number;
  pod: number;
  final_destination?: string;
  freight_type: string;
  service_type: string;
  incoterms: string;
  status: string;
  notes?: string;
}

export interface SeaExportMBL {
  id: number;
  job: number;
  job_no?: string;
  booking: number;
  booking_no?: string;
  mbl_no: string;
  shipping_line: number | null;
  vessel: number | null;
  voyage_no: string;
  etd?: string | null;
  eta?: string | null;
  status: string;
  notes?: string;
  hbl_count?: number;
}

export interface SeaExportHBL {
  id: number;
  mbl: number;
  mbl_no?: string;
  job: number;
  job_no?: string;
  hbl_no: string;
  shipper: number;
  consignee: number;
  notify_party: number | null;
  cargo_description?: string;
  cbm: string;
  packages?: number | null;
  gross_weight_kg?: string | null;
  cargo_details?: Record<string, unknown>;
  status: string;
}

export interface SeaExportContainer {
  id: number;
  hbl: number;
  hbl_no?: string;
  job: number;
  container_no: string;
  size_ft: 20 | 40;
  equipment_type?: string;
  seal_no?: string;
  gross_weight_kg?: string | null;
  net_weight_kg?: string | null;
  status: string;
}

export interface SeaExportLoadPlan {
  id: number;
  transaction_no: string;
  vessel: number | null;
  voyage_no: string;
  sailing_date?: string | null;
  remarks?: string;
  mbl: number | null;
}

export interface SeaExportLoadPlanLine {
  id: number;
  load_plan: number;
  container: number;
  seal_no?: string;
  booking: number | null;
  hbl: number | null;
  allocated_cbm: string;
  allocated_weight_kg?: string;
  allocated_packages?: number;
  remarks?: string;
}

export interface SeaExportPort {
  id: number;
  code: string;
  name: string;
  country?: string;
}

export interface SeaExportVessel {
  id: number;
  name: string;
  imo_number?: string;
}

export interface SeaExportReportsSummary {
  booking_count: number;
  mbl_count: number;
  hbl_count: number;
  container_count: number;
  load_plan_count: number;
}

export interface SeaExportDocumentHtmlResponse {
  payload: Record<string, unknown>;
  html: string;
}

export interface SeaExportMasterInvoiceResponse {
  master: Record<string, unknown>;
  children: Record<string, unknown>[];
  total_children: string;
  master_line_total: string;
}
