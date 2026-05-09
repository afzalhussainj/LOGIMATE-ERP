import { useMemo, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Plus } from 'lucide-react';
import { tenantApi } from '@/api/tenant';
import { Button } from '@/components/ui/Button';
import { Checkbox } from '@/components/ui/Checkbox';
import { Input } from '@/components/ui/Input';
import { ToastStack } from '@/components/ui/ToastStack';
import { useTheme } from '@/hooks/useTheme';
import { useToasts } from '@/hooks/useToasts';
import {
  useAssignPermissionsMutation,
  useAssignUserRolesMutation,
  useCreateRoleMutation,
  useDeleteRoleMutation,
  usePermissionsQuery,
  useRolesQuery,
  useTenantUsersQuery,
  useUpdateRoleMutation,
} from '@/hooks/queries/useTenantAdmin';
import { EmptyState, SettingsCard, SettingsSkeleton } from '@/pages/settings/SettingsShared';

const roleSchema = z.object({
  name: z.string().min(2, 'Role name is required'),
  description: z.string().optional(),
  is_active: z.boolean().optional(),
});

type RoleFormData = z.infer<typeof roleSchema>;

export function RolesPermissionsSettingsPage() {
  const { isDark } = useTheme();
  const { data: roles = [], isLoading: rolesLoading } = useRolesQuery();
  const { data: permissions = [], isLoading: permissionsLoading } = usePermissionsQuery();
  const { data: users = [] } = useTenantUsersQuery();

  const createRoleMutation = useCreateRoleMutation();
  const updateRoleMutation = useUpdateRoleMutation();
  const deleteRoleMutation = useDeleteRoleMutation();
  const assignPermissionsMutation = useAssignPermissionsMutation();
  const assignUserRolesMutation = useAssignUserRolesMutation();

  const [selectedRoleId, setSelectedRoleId] = useState<number | null>(null);
  const [selectedPermissionIds, setSelectedPermissionIds] = useState<number[]>([]);
  const [selectedUserId, setSelectedUserId] = useState<number | null>(null);
  const [selectedUserRoleIds, setSelectedUserRoleIds] = useState<number[]>([]);
  const [isCreateRoleOpen, setIsCreateRoleOpen] = useState(false);
  const [activeTab, setActiveTab] = useState<'manage' | 'assign'>('manage');
  const [loadingUserRoles, setLoadingUserRoles] = useState(false);
  const { toasts, pushToast, dismissToast } = useToasts();

  const createRoleForm = useForm<RoleFormData>({
    resolver: zodResolver(roleSchema),
    defaultValues: { name: '', description: '', is_active: true },
  });

  const roleForm = useForm<RoleFormData>({
    resolver: zodResolver(roleSchema),
    defaultValues: { name: '', description: '', is_active: true },
  });

  const selectedRole = useMemo(
    () => roles.find((role) => role.id === selectedRoleId) ?? null,
    [roles, selectedRoleId]
  );

  const onCreateRole = createRoleForm.handleSubmit(async (values) => {
    try {
      const created = await createRoleMutation.mutateAsync(values);
      setSelectedRoleId(created.id);
      setSelectedPermissionIds(created.permissions?.map((permission) => permission.id) ?? []);
      roleForm.reset({
        name: created.name,
        description: created.description ?? '',
        is_active: created.is_active ?? true,
      });
      createRoleForm.reset({ name: '', description: '', is_active: true });
      setIsCreateRoleOpen(false);
      pushToast('success', 'Role created successfully.');
    } catch (err: any) {
      const detail = err?.response?.data?.error || err?.response?.data?.detail;
      const nameError = err?.response?.data?.name?.[0];
      if (nameError) createRoleForm.setError('name', { type: 'server', message: nameError });
      pushToast('error', detail || nameError || 'Unable to create role.');
    }
  });

  const onUpdateRole = roleForm.handleSubmit(async (values) => {
    if (!selectedRoleId) return;

    try {
      await updateRoleMutation.mutateAsync({ id: selectedRoleId, payload: values });
      pushToast('success', 'Role details updated.');
    } catch (err: any) {
      const detail = err?.response?.data?.error || err?.response?.data?.detail;
      const nameError = err?.response?.data?.name?.[0];
      if (nameError) roleForm.setError('name', { type: 'server', message: nameError });
      pushToast('error', detail || nameError || 'Unable to update role details.');
    }
  });

  const onDeleteRole = async () => {
    if (!selectedRoleId) return;

    try {
      await deleteRoleMutation.mutateAsync(selectedRoleId);
      setSelectedRoleId(null);
      setSelectedPermissionIds([]);
      roleForm.reset({ name: '', description: '', is_active: true });
      pushToast('success', 'Role deleted successfully.');
    } catch (err: any) {
      const detail = err?.response?.data?.error || err?.response?.data?.detail;
      pushToast('error', detail || 'Unable to delete role.');
    }
  };

  const savePermissions = async () => {
    if (!selectedRoleId) return;

    try {
      await assignPermissionsMutation.mutateAsync({
        id: selectedRoleId,
        payload: { permission_ids: selectedPermissionIds },
      });
      pushToast('success', 'Role permissions updated.');
    } catch {
      pushToast('error', 'Unable to save role permissions.');
    }
  };

  const saveUserRoles = async () => {
    if (!selectedUserId) return;

    try {
      await assignUserRolesMutation.mutateAsync({
        userId: selectedUserId,
        payload: { role_ids: selectedUserRoleIds },
      });
      pushToast('success', 'User roles assigned.');
    } catch {
      pushToast('error', 'Unable to assign user roles.');
    }
  };

  const selectUser = async (userId: number | null) => {
    setSelectedUserId(userId);
    setSelectedUserRoleIds([]);

    if (!userId) return;

    setLoadingUserRoles(true);
    try {
      const detail = await tenantApi.getUserRoles(userId);
      setSelectedUserRoleIds(detail.role_ids ?? []);
    } catch {
      const selectedUser = users.find((user) => user.id === userId);
      const fallbackRoleIds = selectedUser?.roles?.map((role) => role.id) ?? [];
      setSelectedUserRoleIds(fallbackRoleIds);
      pushToast('error', 'Could not load assigned roles for the selected user.');
    } finally {
      setLoadingUserRoles(false);
    }
  };

  const selectRole = (roleId: number) => {
    const role = roles.find((entry) => entry.id === roleId);
    setSelectedRoleId(roleId);
    setSelectedPermissionIds(role?.permissions?.map((permission) => permission.id) ?? []);
    roleForm.reset({
      name: role?.name ?? '',
      description: role?.description ?? '',
      is_active: role?.is_active ?? true,
    });
  };

  const isLoading = rolesLoading || permissionsLoading;

  return (
    <>
      <ToastStack toasts={toasts} onDismiss={dismissToast} />
      <SettingsCard title="Roles & Permissions" subtitle="Create roles, assign permissions, and map roles to users.">
        <div className={`border-b mb-4 ${isDark ? 'border-gray-700' : 'border-gray-200'}`}>
          <nav className="flex space-x-8 -mb-px">
            <button
              type="button"
              onClick={() => setActiveTab('manage')}
              className={`inline-flex items-center py-3 px-1 border-b-2 font-medium text-sm transition-all ${
                activeTab === 'manage'
                  ? isDark
                    ? 'border-blue-400 text-blue-400'
                    : 'border-blue-600 text-blue-600'
                  : isDark
                    ? 'border-transparent text-gray-400 hover:text-gray-300'
                    : 'border-transparent text-gray-500 hover:text-gray-700'
              }`}
            >
              Manage Roles
            </button>
            <button
              type="button"
              onClick={() => setActiveTab('assign')}
              className={`inline-flex items-center py-3 px-1 border-b-2 font-medium text-sm transition-all ${
                activeTab === 'assign'
                  ? isDark
                    ? 'border-blue-400 text-blue-400'
                    : 'border-blue-600 text-blue-600'
                  : isDark
                    ? 'border-transparent text-gray-400 hover:text-gray-300'
                    : 'border-transparent text-gray-500 hover:text-gray-700'
              }`}
            >
              Assign Roles
            </button>
          </nav>
        </div>

        {activeTab === 'manage' && (
          <div className="flex justify-end mb-4">
            <Button type="button" onClick={() => setIsCreateRoleOpen(true)}>
              <Plus className="h-4 w-4 mr-2" />
              Create Role
            </Button>
          </div>
        )}

        <div className="h-[48vh] min-h-0 overflow-hidden">
          {isLoading ? (
            <SettingsSkeleton />
          ) : activeTab === 'manage' ? (
            roles.length === 0 ? (
              <div className="space-y-5">
                <EmptyState
                  title="No roles created"
                  description="Create your first role to start assigning permissions and user access."
                />
              </div>
            ) : (
              <div className="h-full min-h-0 grid lg:grid-cols-12 gap-6 overflow-hidden">
                <div className="lg:col-span-4 min-h-0 space-y-5">
                  <div>
                    <h3 className={`font-semibold mb-3 ${isDark ? 'text-gray-200' : 'text-gray-900'}`}>All Roles</h3>
                    <div className="space-y-1.5">
                      {roles.map((role) => (
                        <button
                          key={role.id}
                          type="button"
                          onClick={() => selectRole(role.id)}
                          className={`w-full text-left rounded-xl px-4 py-3 text-sm font-medium transition-all border ${
                            selectedRoleId === role.id
                              ? isDark
                                ? 'bg-indigo-500/20 text-indigo-200 border-indigo-500/40 shadow-sm'
                                : 'bg-indigo-50 text-indigo-700 border-indigo-300 shadow-sm'
                              : isDark
                                ? 'bg-gray-900/30 border-gray-800 hover:border-gray-700 text-gray-300'
                                : 'bg-white border-gray-200 hover:border-gray-300 text-gray-700'
                          }`}
                        >
                          {role.name}
                        </button>
                      ))}
                    </div>
                  </div>
                </div>

                <div className="lg:col-span-8 min-h-0 h-[30rem] space-y-5 overflow-y-auto pr-1">
                  {selectedRole ? (
                    <>
                      <div className={`rounded-xl border p-5 ${isDark ? 'bg-gradient-to-br from-indigo-500/10 to-purple-500/5 border-indigo-500/30' : 'bg-gradient-to-br from-indigo-50 to-purple-50 border-indigo-200'}`}>
                        <h3 className={`font-semibold text-lg mb-4 ${isDark ? 'text-white' : 'text-gray-900'}`}>Role Details</h3>
                        <form onSubmit={onUpdateRole} className="space-y-3">
                          <Input label="Role Name" error={roleForm.formState.errors.name?.message} {...roleForm.register('name')} />
                          <Input label="Description" {...roleForm.register('description')} />
                          <label className={`flex items-center gap-2 text-sm ${isDark ? 'text-gray-300' : 'text-gray-700'}`}>
                            <Checkbox isDark={isDark} {...roleForm.register('is_active')} />
                            Active Role
                          </label>
                          <div className="flex justify-end gap-2">
                            <Button
                              type="button"
                              onClick={onDeleteRole}
                              isLoading={deleteRoleMutation.isPending}
                              className="bg-red-600 hover:bg-red-700"
                            >
                              Delete Role
                            </Button>
                            <Button type="submit" isLoading={updateRoleMutation.isPending}>
                              Save Changes
                            </Button>
                          </div>
                        </form>
                      </div>

                      <div className={`rounded-xl border p-5 ${isDark ? 'bg-gray-900/30 border-gray-800' : 'bg-white border-gray-200'}`}>
                        <h3 className={`font-semibold text-lg mb-4 ${isDark ? 'text-white' : 'text-gray-900'}`}>Permissions</h3>
                        <div className="grid md:grid-cols-2 gap-3 mb-5">
                          {permissions.map((permission) => {
                            const isChecked = selectedPermissionIds.includes(permission.id);
                            return (
                              <label
                                key={permission.id}
                                className={`flex items-start gap-3 rounded-xl border p-4 cursor-pointer transition-all ${
                                  isChecked
                                    ? isDark
                                      ? 'bg-indigo-500/10 border-indigo-500/40 shadow-sm'
                                      : 'bg-indigo-50 border-indigo-300 shadow-sm'
                                    : isDark
                                      ? 'bg-gray-900/30 border-gray-800 hover:border-gray-700'
                                      : 'bg-white border-gray-200 hover:border-gray-300'
                                }`}
                              >
                                <Checkbox
                                  isDark={isDark}
                                  checked={isChecked}
                                  onChange={(event) => {
                                    if (event.target.checked) {
                                      setSelectedPermissionIds((prev) => [...prev, permission.id]);
                                    } else {
                                      setSelectedPermissionIds((prev) => prev.filter((id) => id !== permission.id));
                                    }
                                  }}
                                />
                                <div className="flex-1">
                                  <div className={`font-medium text-sm ${isDark ? 'text-gray-200' : 'text-gray-900'}`}>
                                    {permission.key}
                                  </div>
                                  {permission.module_label && (
                                    <div className={`text-xs mt-1 ${isDark ? 'text-indigo-300' : 'text-indigo-600'}`}>
                                      Module: {permission.module_label}
                                    </div>
                                  )}
                                  {permission.description && (
                                    <div className={`text-xs mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
                                      {permission.description}
                                    </div>
                                  )}
                                </div>
                              </label>
                            );
                          })}
                        </div>
                        <div className="flex justify-end">
                          <Button
                            type="button"
                            onClick={savePermissions}
                            isLoading={assignPermissionsMutation.isPending}
                          >
                            Save Permissions
                          </Button>
                        </div>
                      </div>
                    </>
                  ) : (
                    <div className={`rounded-xl border p-16 text-center ${isDark ? 'bg-gray-900/30 border-gray-800' : 'bg-gray-50 border-gray-200'}`}>
                      <div className={`text-5xl mb-3 ${isDark ? 'text-gray-700' : 'text-gray-300'}`}>🔒</div>
                      <h3 className={`font-semibold mb-1 ${isDark ? 'text-gray-300' : 'text-gray-700'}`}>
                        Select a role to begin
                      </h3>
                      <p className={`text-sm ${isDark ? 'text-gray-500' : 'text-gray-500'}`}>
                        Choose a role from the sidebar to view details and assign permissions.
                      </p>
                    </div>
                  )}
                </div>
              </div>
            )
          ) : (
            <div className="h-full min-h-0 overflow-y-auto pr-1">
              <div className={`rounded-xl border p-5 ${isDark ? 'bg-gray-900/30 border-gray-800' : 'bg-white border-gray-200'}`}>
                <h3 className={`font-semibold text-lg mb-4 ${isDark ? 'text-white' : 'text-gray-900'}`}>User Role Assignment</h3>
                <p className={`text-sm mb-5 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
                  Select a user and assign them one or more roles to control their access level.
                </p>
                <div className="space-y-4">
                  <div>
                    <label className={`block text-sm font-medium mb-2 ${isDark ? 'text-gray-300' : 'text-gray-700'}`}>Select User</label>
                    <select
                      value={selectedUserId ?? ''}
                      onChange={(event) => {
                        void selectUser(Number(event.target.value) || null);
                      }}
                      className={`w-full rounded-lg border px-4 py-2.5 text-sm transition-colors ${
                        isDark
                          ? 'bg-gray-900/50 border-gray-800 text-gray-100 focus:border-indigo-500'
                          : 'bg-white border-gray-300 text-gray-900 focus:border-indigo-500'
                      }`}
                    >
                      <option value="">Choose a user...</option>
                      {users.map((user) => (
                        <option key={user.id} value={user.id}>
                          {user.username} — {user.email}
                        </option>
                      ))}
                    </select>
                  </div>
                  
                  {selectedUserId && (
                    <div>
                      <label className={`block text-sm font-medium mb-3 ${isDark ? 'text-gray-300' : 'text-gray-700'}`}>Assign Roles</label>
                      {loadingUserRoles && (
                        <p className={`text-xs mb-2 ${isDark ? 'text-gray-400' : 'text-gray-500'}`}>
                          Loading assigned roles...
                        </p>
                      )}
                      <div className="grid sm:grid-cols-2 gap-3">
                        {roles.map((role) => {
                          const isChecked = selectedUserRoleIds.includes(role.id);
                          return (
                            <label
                              key={`assign-role-${role.id}`}
                              className={`flex items-center gap-3 rounded-xl border p-4 cursor-pointer transition-all ${
                                isChecked
                                  ? isDark
                                    ? 'bg-indigo-500/10 border-indigo-500/40'
                                    : 'bg-indigo-50 border-indigo-300'
                                  : isDark
                                    ? 'bg-gray-900/30 border-gray-800 hover:border-gray-700'
                                    : 'bg-white border-gray-200 hover:border-gray-300'
                              }`}
                            >
                              <Checkbox
                                isDark={isDark}
                                checked={isChecked}
                                disabled={loadingUserRoles}
                                onChange={(event) => {
                                  if (event.target.checked) {
                                    setSelectedUserRoleIds((prev) => [...prev, role.id]);
                                  } else {
                                    setSelectedUserRoleIds((prev) => prev.filter((id) => id !== role.id));
                                  }
                                }}
                              />
                              <span className={`font-medium text-sm ${isDark ? 'text-gray-200' : 'text-gray-900'}`}>
                                {role.name}
                              </span>
                            </label>
                          );
                        })}
                      </div>
                    </div>
                  )}
                </div>
                
                <div className="flex justify-end mt-5">
                  <Button
                    type="button"
                    onClick={saveUserRoles}
                    isLoading={assignUserRolesMutation.isPending}
                    disabled={!selectedUserId}
                  >
                    Save Role Assignments
                  </Button>
                </div>
              </div>
            </div>
          )}
        </div>
      </SettingsCard>

      {isCreateRoleOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center">
          <div className="fixed inset-0 bg-black/60 backdrop-blur-sm" onClick={() => setIsCreateRoleOpen(false)} />
          <div className={`relative z-50 w-full max-w-2xl rounded-2xl border p-6 shadow-lg ${isDark ? 'bg-gray-950 border-gray-800' : 'bg-white border-gray-200'}`}>
            <button
              type="button"
              onClick={() => setIsCreateRoleOpen(false)}
              className={`absolute right-4 top-4 rounded-sm opacity-70 transition-opacity hover:opacity-100 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}
            >
              <span className="text-lg">×</span>
              <span className="sr-only">Close</span>
            </button>

            <div className="mb-6">
              <h3 className={`text-lg font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
                Create New Role
              </h3>
            </div>

            <form onSubmit={onCreateRole} className="space-y-4">
              <Input
                label="Role Name *"
                error={createRoleForm.formState.errors.name?.message}
                {...createRoleForm.register('name')}
              />
              <Input
                label="Description"
                {...createRoleForm.register('description')}
              />
              <label className={`flex items-center gap-2 text-sm ${isDark ? 'text-gray-300' : 'text-gray-700'}`}>
                <Checkbox isDark={isDark} {...createRoleForm.register('is_active')} />
                Active Role
              </label>

              <div className="pt-4 flex justify-end gap-3">
                <button
                  type="button"
                  onClick={() => setIsCreateRoleOpen(false)}
                  className={`px-4 py-2 rounded-lg text-sm font-medium ${isDark ? 'bg-gray-800 text-gray-200' : 'bg-gray-100 text-gray-700'}`}
                >
                  Cancel
                </button>
                <Button type="submit" isLoading={createRoleMutation.isPending}>
                  Create Role
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </>
  );
}
