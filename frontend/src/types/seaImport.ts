import type { Paginated } from '@/types/foundation';

export interface SeaImportBooking {
  id: number;
  branch: number | null;
  booking_no: string;
  booking_date: string;
  customer: number;
  job: number;
  job_no?: string;
  workflow_stage: string;
  shipment_details: Record<string, unknown>;
  notes?: string;
}

export interface SeaImportMBL {
  id: number;
  booking: number;
  booking_no?: string;
  job_id?: number;
  mbl_no: string;
  shipping_line: number;
  vessel: number | null;
  voyage_no: string;
  pol: number;
  pod: number;
  etd?: string | null;
  eta?: string | null;
  notes?: string;
}

export interface SeaImportHBL {
  id: number;
  mbl: number;
  mbl_no?: string;
  job: number;
  job_no?: string;
  hbl_no: string;
  shipper: number;
  consignee: number;
  cargo_details: Record<string, unknown>;
  gross_weight?: string | null;
  packages?: number | null;
  arrival_acknowledged_at?: string | null;
}

export interface SeaImportContainer {
  id: number;
  hbl: number;
  hbl_no?: string;
  job: number;
  container_no: string;
  size_ft: 20 | 40;
  equipment_type?: string;
  seal_no?: string;
  status: string;
}

export interface SeaImportDemurrage {
  id: number;
  kind: string;
  job: number;
  container: number | null;
  vendor_party: number | null;
  free_days: number;
  period_start: string;
  period_end: string;
  daily_rate: string;
  billable_days: number;
  calculated_amount: string;
  notes?: string;
}

export interface SeaImportDeliveryOrder {
  id: number;
  hbl: number;
  hbl_no?: string;
  consignee: number;
  do_number: string;
  status: string;
  issued_at?: string | null;
  release_instructions?: string;
}

export interface SeaImportPort {
  id: number;
  code: string;
  name: string;
  country?: string;
}

export interface SeaImportVessel {
  id: number;
  name: string;
  imo_number?: string;
}

export interface SeaImportReportsSummary {
  booking_count: number;
  mbl_count: number;
  hbl_count: number;
  container_count: number;
  containers_by_status: Record<string, number>;
  open_delivery_orders: number;
}

export interface DeliveryOrderPrintResponse {
  payload: Record<string, unknown>;
  html: string;
}

export type PaginatedBookings = Paginated<SeaImportBooking>;
export type PaginatedMBLs = Paginated<SeaImportMBL>;
export type PaginatedHBLs = Paginated<SeaImportHBL>;
export type PaginatedContainers = Paginated<SeaImportContainer>;
