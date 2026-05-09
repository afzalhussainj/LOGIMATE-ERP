export type WarehouseDocStatus = 'draft' | 'posted';

export interface WarehouseLocation {
  id: number;
  location_code: string;
  rack: string;
  zone: string;
  area: string;
  is_active: boolean;
  max_weight_kg: string | null;
  max_cbm: string | null;
  notes: string;
  created_at: string;
  updated_at: string;
}

export interface WarehouseItem {
  id: number;
  job: number;
  job_no?: string;
  sequence_no: number;
  description: string;
  sku: string;
  created_at: string;
  updated_at: string;
}

export interface WarehouseInwardLine {
  id: number;
  warehouse_item: number;
  description_create?: string;
  item_description_snapshot?: string;
  packages?: number | null;
  quantity: string;
  weight_kg?: string | null;
  cbm?: string | null;
  location: number;
}

export interface WarehouseInward {
  id: number;
  job: number;
  branch?: number | null;
  bill_reference: string;
  inward_no: string;
  inward_date: string;
  status: WarehouseDocStatus;
  status_display?: string;
  notes: string;
  posted_at?: string | null;
  posted_by?: number | null;
  lines: WarehouseInwardLine[];
  created_at: string;
  updated_at: string;
}

export interface WarehouseOutwardLine {
  id: number;
  warehouse_item: number;
  location: number;
  quantity: string;
}

export interface WarehouseOutward {
  id: number;
  job: number;
  outward_no: string;
  outward_date: string;
  status: WarehouseDocStatus;
  status_display?: string;
  notes: string;
  posted_at?: string | null;
  posted_by?: number | null;
  lines: WarehouseOutwardLine[];
  created_at: string;
  updated_at: string;
}

export interface WarehouseStockBalanceRow {
  id: number;
  job: number;
  job_no: string;
  warehouse_item: number;
  item_description: string;
  location: number;
  location_code: string;
  quantity_total: string;
  quantity_available: string;
  quantity_remaining: string;
  updated_at: string;
}

export interface WarehouseMovementRow {
  id: number;
  job: number;
  warehouse_item: number;
  kind: string;
  kind_display?: string;
  quantity: string;
  location_from: number | null;
  location_to: number | null;
  reference_kind: string;
  reference_id: number;
  notes: string;
  created_at: string;
}

export interface WarehouseTransfer {
  id: number;
  job: number;
  warehouse_item: number;
  from_location: number;
  to_location: number;
  quantity: string;
  transfer_date: string;
  reference_no: string;
}

export interface WarehouseDamageLoss {
  id: number;
  job: number;
  warehouse_item: number;
  location: number;
  kind: string;
  quantity: string;
  remarks: string;
  recorded_date: string;
  recorded_by: number | null;
}

export interface WarehouseAdjustment {
  id: number;
  job: number;
  warehouse_item: number;
  location: number;
  direction: 'increase' | 'decrease';
  quantity: string;
  reason: string;
  adjustment_date: string;
  created_by: number | null;
}

export interface WarehouseStockReport {
  balances: WarehouseStockBalanceRow[];
  totals: {
    quantity_total: string;
    quantity_available: string;
    quantity_remaining: string;
  };
}

export interface WarehouseMovementReport {
  count: number;
  results: WarehouseMovementRow[];
}
