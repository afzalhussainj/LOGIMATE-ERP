import { apiClient } from '@/api/client';
import type {
  AssignRolePermissionsPayload,
  AssignUserRolesPayload,
  CreateRolePayload,
  CreateTenantUserPayload,
  TenantPermission,
  TenantRole,
  TenantSettings,
  TenantUser,
  TenantUserRoleDetail,
  UpdateRolePayload,
  UpdateTenantSettingsPayload,
  UpdateTenantUserPayload,
} from '@/types/tenant';

const TENANT_BASE = '/tenant';

export const tenantApi = {
  getSettings: async () => {
    const { data } = await apiClient.get<TenantSettings>(`${TENANT_BASE}/settings/`);
    return data;
  },

  updateSettings: async (payload: UpdateTenantSettingsPayload) => {
    const { data } = await apiClient.patch<TenantSettings>(`${TENANT_BASE}/settings/`, payload);
    return data;
  },

  getUsers: async () => {
    const { data } = await apiClient.get(`${TENANT_BASE}/users/`, {
      params: { page_size: 500 },
    });

    // Support both plain list and paginated/object response shapes.
    if (Array.isArray(data)) {
      return data as TenantUser[];
    }

    if (data && Array.isArray((data as { results?: unknown[] }).results)) {
      return (data as { results: TenantUser[] }).results;
    }

    if (data && Array.isArray((data as { users?: unknown[] }).users)) {
      return (data as { users: TenantUser[] }).users;
    }

    return [] as TenantUser[];
  },

  createUser: async (payload: CreateTenantUserPayload) => {
    const { data } = await apiClient.post<TenantUser>(`${TENANT_BASE}/users/`, payload);
    return data;
  },

  updateUser: async (id: number, payload: UpdateTenantUserPayload) => {
    const { data } = await apiClient.patch<TenantUser>(`${TENANT_BASE}/users/${id}/`, payload);
    return data;
  },

  deleteUser: async (id: number) => {
    const { data } = await apiClient.delete<{ success: boolean }>(`${TENANT_BASE}/users/${id}/`);
    return data;
  },

  getRoles: async () => {
    const { data } = await apiClient.get(`${TENANT_BASE}/rbac/roles/`, {
      params: { page_size: 500 },
    });

    if (Array.isArray(data)) {
      return data as TenantRole[];
    }

    if (data && Array.isArray((data as { results?: unknown[] }).results)) {
      return (data as { results: TenantRole[] }).results;
    }

    return [] as TenantRole[];
  },

  createRole: async (payload: CreateRolePayload) => {
    const { data } = await apiClient.post<TenantRole>(`${TENANT_BASE}/rbac/roles/`, payload);
    return data;
  },

  updateRole: async (id: number, payload: UpdateRolePayload) => {
    const { data } = await apiClient.patch<TenantRole>(`${TENANT_BASE}/rbac/roles/${id}/`, payload);
    return data;
  },

  deleteRole: async (id: number) => {
    const { data } = await apiClient.delete<{ success: boolean }>(`${TENANT_BASE}/rbac/roles/${id}/`);
    return data;
  },

  getPermissions: async () => {
    const { data } = await apiClient.get(`${TENANT_BASE}/rbac/permissions/`, {
      params: { page_size: 500 },
    });

    if (Array.isArray(data)) {
      return data as TenantPermission[];
    }

    if (data && Array.isArray((data as { results?: unknown[] }).results)) {
      return (data as { results: TenantPermission[] }).results;
    }

    return [] as TenantPermission[];
  },

  createPermission: async (payload: { key: string; label: string; description?: string }) => {
    const { data } = await apiClient.post<TenantPermission>(`${TENANT_BASE}/rbac/permissions/`, payload);
    return data;
  },

  assignPermissionsToRole: async (id: number, payload: AssignRolePermissionsPayload) => {
    const { data } = await apiClient.put<TenantRole>(`${TENANT_BASE}/rbac/roles/${id}/permissions/`, payload);
    return data;
  },

  assignRolesToUser: async (userId: number, payload: AssignUserRolesPayload) => {
    const { data } = await apiClient.put<TenantUser>(`${TENANT_BASE}/rbac/users/${userId}/roles/`, payload);
    return data;
  },

  getUserRoles: async (userId: number) => {
    const { data } = await apiClient.get<TenantUserRoleDetail>(`${TENANT_BASE}/rbac/users/${userId}/roles/`);
    return data;
  },
};
