export interface TenantSettings {
  tenant_id?: string | number;
  tenant_name?: string;
  theme_dark_mode: boolean;
  location: string;
  currency: string;
  financial_year_start: string;
  financial_year_end: string;
}

export type UpdateTenantSettingsPayload = Partial<TenantSettings>;

export interface TenantUser {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  full_name?: string;
  is_active: boolean;
  account_type: 'TENANT_OWNER' | 'TENANT_USER';
  roles?: Array<{ id: number; name?: string }>;
}

export interface CreateTenantUserPayload {
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  password: string;
  is_active?: boolean;
}

export type UpdateTenantUserPayload = Partial<
  Omit<CreateTenantUserPayload, 'password'>
> & {
  password?: string;
};

export interface TenantPermission {
  id: number;
  key: string;
  description?: string;
  module?: number;
  module_key?: string;
  module_label?: string;
  is_active?: boolean;
}

export interface TenantRole {
  id: number;
  name: string;
  description?: string;
  tenant?: number;
  is_system_role?: boolean;
  is_active?: boolean;
  permission_count?: number;
  created_at?: string;
  updated_at?: string;
  permissions?: TenantPermission[];
}

export interface CreateRolePayload {
  name: string;
  description?: string;
  is_active?: boolean;
}

export interface UpdateRolePayload {
  name?: string;
  description?: string;
  is_active?: boolean;
}

export interface AssignRolePermissionsPayload {
  permission_ids: number[];
}

export interface AssignUserRolesPayload {
  role_ids: number[];
}

export interface TenantUserRoleDetail {
  user_id: number;
  role_ids: number[];
  roles: Array<{ id: number; name: string }>;
}
