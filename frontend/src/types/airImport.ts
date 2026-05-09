export type AirImportHawbStatus = 'created' | 'arrived' | 'delivered';

export type DeliveryOrderStatus = 'draft' | 'issued' | 'cancelled';

export interface AirImportMAWB {
  id: number;
  airline: number | null;
  mawb_no: string;
  flight_no: string;
  arrival_date: string | null;
  total_weight: string | null;
  total_pieces: number | null;
  origin: string;
  destination: string;
  notes: string;
  hawb_count: number;
  created_at: string;
  updated_at: string;
}

export interface AirImportHAWB {
  id: number;
  mawb: number;
  mawb_no?: string;
  hawb_no: string;
  job: number;
  job_no?: string;
  consignee: number;
  shipper: number | null;
  weight: string | null;
  pieces: number | null;
  cargo_details: Record<string, unknown>;
  status: AirImportHawbStatus;
  status_display?: string;
  created_at: string;
  updated_at: string;
}

export interface ManifestResponse {
  manifest: {
    mawb_no: string;
    flight_no: string;
    arrival_date: string;
    origin: string;
    destination: string;
    total_weight: string;
    total_pieces: number | null;
    hawbs: Array<{
      hawb_no: string;
      job_no: string;
      consignee: string;
      shipper: string;
      pieces: number | null;
      weight: string;
      status: string;
      cargo_details: Record<string, unknown>;
    }>;
    generated_at: string;
  };
  html: string;
}

export interface AirImportDeliveryOrder {
  id: number;
  hawb: number;
  hawb_no?: string;
  do_number: string;
  status: DeliveryOrderStatus;
  issued_at: string | null;
  delivery_instructions: string;
  created_at: string;
  updated_at: string;
}

export interface AirImportAmendment {
  id: number;
  mawb: number | null;
  hawb: number | null;
  amendment_no: string;
  subject: string;
  body: string;
  previous_snapshot: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface AirImportStatusHistoryRow {
  id: number;
  hawb: number;
  from_status: string;
  to_status: string;
  changed_by: number | null;
  note: string;
  created_at: string;
}
