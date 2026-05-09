/**
 * API contract types for auth and session.
 */

export type AccountType = 'PLATFORM_OWNER' | 'TENANT_OWNER' | 'TENANT_USER';

export interface User {
  id: number;
  email: string;
  username: string;
  first_name: string;
  last_name: string;
  full_name: string;
  account_type: AccountType;
  is_active: boolean;
  created_at: string;
}

export interface Tenant {
  id: number;
  name: string;
  slug: string;
  is_active: boolean;
}

export interface Module {
  id: number;
  key: string;
  label: string;
}

export interface Role {
  id: number;
  name: string;
}

export interface AuthUser {
  user_id: string;
  email: string;
  account_type: AccountType;
  tenant_id: string | null;
  enabled_modules: string[];
}

export interface LoginRequest {
  email_or_username: string;
  password: string;
  remember_me?: boolean;
}

export interface LoginResponse {
  message: string;
}

export interface SessionResponse {
  user: User;
  tenant: Tenant | null;
  enabled_modules: Module[];
  roles: Role[];
  permissions: string[];
  theme_dark_mode?: boolean;
}

export interface RefreshResponse {
  access_token: string;
}

export interface ApiError {
  message: string;
  error?: string;
  code?: string;
  status?: number;
}
