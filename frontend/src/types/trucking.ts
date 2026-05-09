export type TruckingTripStatus =
  | 'assigned'
  | 'picked_up'
  | 'in_transit'
  | 'delivered'
  | 'completed';

export interface TruckingVehicle {
  id: number;
  truck_no: string;
  vehicle_type: string;
  is_active: boolean;
}

export interface TruckingDriver {
  id: number;
  full_name: string;
  phone: string;
  is_active: boolean;
}

export interface TruckingContainer {
  id: number;
  job: number;
  job_no?: string;
  container_no: string;
  sea_import_container: number | null;
  sea_export_container: number | null;
  notes: string;
}

export interface TruckingStatusHistoryRow {
  id: number;
  from_status: string;
  to_status: string;
  note: string;
  changed_by: number | null;
  created_at: string;
}

export interface TruckingTrip {
  id: number;
  tenant: number;
  trucking_container: number;
  trip_no: string;
  job: number;
  job_no: string;
  container_no: string;
  customer_party: number;
  vehicle: number;
  driver: number;
  pickup_location: string;
  delivery_location: string;
  from_location_code: string;
  to_location_code: string;
  distance_km: string | null;
  planned_dispatch_at: string | null;
  actual_dispatch_at: string | null;
  planned_delivery_at: string | null;
  actual_delivery_at: string | null;
  status: TruckingTripStatus;
  status_display?: string;
  notes: string;
  status_history: TruckingStatusHistoryRow[];
}

export interface TruckingDeliveryConfirmation {
  id: number;
  trip: number;
  receiver_name: string;
  remarks: string;
  signature_reference: string;
}

export interface TruckingReportSummary {
  trip_counts_by_status: Record<string, number>;
  total_trips: number;
}
