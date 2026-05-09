export interface AirExportMAWB {
  id: number;
  job: number;
  job_no?: string;
  airline: number | null;
  mawb_no: string;
  flight_no: string;
  departure_date: string | null;
  origin: string;
  destination: string;
  total_weight: string | null;
  total_pieces: number | null;
  status: string;
  notes: string;
  hawb_count?: number;
  created_at: string;
  updated_at: string;
}

export interface AirExportHAWB {
  id: number;
  mawb: number;
  mawb_no?: string;
  job: number;
  job_no?: string;
  hawb_no: string;
  shipper: number | null;
  consignee: number;
  weight: string | null;
  pieces: number | null;
  cargo_details: Record<string, unknown>;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface ManifestResponse {
  manifest: Record<string, unknown>;
  html: string;
}

export interface DocumentPrintResponse {
  payload: Record<string, unknown>;
  html: string;
}

export interface AirExportCommissionRule {
  id: number;
  name: string;
  basis: string;
  percent_rate: string | null;
  fixed_amount: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface CommissionPreview {
  job_id: number;
  salesperson_id: number | null;
  rule: { id: number; name: string; basis: string } | null;
  revenue_base: string;
  profit_base: string;
  commission_amount: string;
  detail?: string;
}
