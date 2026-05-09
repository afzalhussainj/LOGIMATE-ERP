import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { tenantApi } from '@/api/tenant';
import type {
  AssignRolePermissionsPayload,
  AssignUserRolesPayload,
  CreateRolePayload,
  CreateTenantUserPayload,
  UpdateRolePayload,
  UpdateTenantSettingsPayload,
  UpdateTenantUserPayload,
} from '@/types/tenant';

const tenantQueryKeys = {
  settings: ['tenant', 'settings'] as const,
  users: ['tenant', 'users'] as const,
  roles: ['tenant', 'roles'] as const,
  permissions: ['tenant', 'permissions'] as const,
};

export function useTenantSettingsQuery() {
  return useQuery({
    queryKey: tenantQueryKeys.settings,
    queryFn: tenantApi.getSettings,
  });
}

export function useUpdateTenantSettingsMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (payload: UpdateTenantSettingsPayload) => tenantApi.updateSettings(payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: tenantQueryKeys.settings });
    },
  });
}

export function useTenantUsersQuery() {
  return useQuery({
    queryKey: tenantQueryKeys.users,
    queryFn: tenantApi.getUsers,
  });
}

export function useCreateTenantUserMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (payload: CreateTenantUserPayload) => tenantApi.createUser(payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: tenantQueryKeys.users });
    },
  });
}

export function useUpdateTenantUserMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, payload }: { id: number; payload: UpdateTenantUserPayload }) =>
      tenantApi.updateUser(id, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: tenantQueryKeys.users });
    },
  });
}

export function useRolesQuery() {
  return useQuery({
    queryKey: tenantQueryKeys.roles,
    queryFn: tenantApi.getRoles,
  });
}

export function useCreateRoleMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (payload: CreateRolePayload) => tenantApi.createRole(payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: tenantQueryKeys.roles });
    },
  });
}

export function useUpdateRoleMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, payload }: { id: number; payload: UpdateRolePayload }) =>
      tenantApi.updateRole(id, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: tenantQueryKeys.roles });
    },
  });
}

export function useDeleteRoleMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: number) => tenantApi.deleteRole(id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: tenantQueryKeys.roles });
    },
  });
}

export function useAssignPermissionsMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, payload }: { id: number; payload: AssignRolePermissionsPayload }) =>
      tenantApi.assignPermissionsToRole(id, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: tenantQueryKeys.roles });
    },
  });
}

export function usePermissionsQuery() {
  return useQuery({
    queryKey: tenantQueryKeys.permissions,
    queryFn: tenantApi.getPermissions,
  });
}

export function useAssignUserRolesMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ userId, payload }: { userId: number; payload: AssignUserRolesPayload }) =>
      tenantApi.assignRolesToUser(userId, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: tenantQueryKeys.users });
    },
  });
}
