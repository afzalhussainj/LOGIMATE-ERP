/** Mirrors backend JobModuleType choices for operational documents. */
export const MODULE_TYPE_OPTIONS = [
  { value: 'air_import', label: 'Air import' },
  { value: 'air_export', label: 'Air export' },
  { value: 'sea_import', label: 'Sea import' },
  { value: 'sea_export', label: 'Sea export' },
  { value: 'custom_clearance', label: 'Custom clearance' },
  { value: 'warehouse', label: 'Warehouse' },
  { value: 'trucking', label: 'Trucking' },
] as const;
