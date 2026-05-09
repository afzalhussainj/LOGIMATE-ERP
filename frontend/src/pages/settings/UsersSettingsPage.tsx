import { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Plus } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { ToastStack } from '@/components/ui/ToastStack';
import { useTheme } from '@/hooks/useTheme';
import { useToasts } from '@/hooks/useToasts';
import {
  useCreateTenantUserMutation,
  useTenantUsersQuery,
  useUpdateTenantUserMutation,
} from '@/hooks/queries/useTenantAdmin';
import { EmptyState, SettingsCard, SettingsSkeleton } from '@/pages/settings/SettingsShared';
import type { TenantUser } from '@/types/tenant';

const createUserSchema = z.object({
  username: z.string().min(3, 'Username is required'),
  email: z.string().email('Valid email is required'),
  first_name: z.string().min(1, 'First name is required'),
  last_name: z.string().min(1, 'Last name is required'),
  password: z.string().min(8, 'Password must be at least 8 characters'),
  is_active: z.boolean(),
});

const updateUserSchema = z.object({
  username: z.string().min(3, 'Username is required'),
  email: z.string().email('Valid email is required'),
  first_name: z.string().min(1, 'First name is required'),
  last_name: z.string().min(1, 'Last name is required'),
  is_active: z.boolean(),
});

type CreateUserFormData = z.infer<typeof createUserSchema>;
type UpdateUserFormData = z.infer<typeof updateUserSchema>;

export function UsersSettingsPage() {
  const USERS_PER_PAGE = 5;
  const { isDark } = useTheme();
  const { data, isLoading } = useTenantUsersQuery();
  const users = Array.isArray(data) ? data : [];
  const createMutation = useCreateTenantUserMutation();
  const updateMutation = useUpdateTenantUserMutation();

  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [editingUser, setEditingUser] = useState<TenantUser | null>(null);
  const [currentPage, setCurrentPage] = useState(1);
  const { toasts, pushToast, dismissToast } = useToasts();

  const totalPages = Math.max(1, Math.ceil(users.length / USERS_PER_PAGE));
  const startIndex = (currentPage - 1) * USERS_PER_PAGE;
  const paginatedUsers = users.slice(startIndex, startIndex + USERS_PER_PAGE);

  useEffect(() => {
    if (currentPage > totalPages) {
      setCurrentPage(totalPages);
    }
  }, [currentPage, totalPages]);

  const createForm = useForm<CreateUserFormData>({
    resolver: zodResolver(createUserSchema),
    defaultValues: {
      username: '',
      email: '',
      first_name: '',
      last_name: '',
      password: '',
      is_active: true,
    },
  });

  const editForm = useForm<UpdateUserFormData>({
    resolver: zodResolver(updateUserSchema),
    defaultValues: {
      username: '',
      email: '',
      first_name: '',
      last_name: '',
      is_active: true,
    },
  });

  const handleCreate = createForm.handleSubmit(async (values) => {
    try {
      await createMutation.mutateAsync(values);
      pushToast('success', 'User created successfully.');
      setIsCreateOpen(false);
      createForm.reset();
    } catch (err: any) {
      const data = err?.response?.data;
      const usernameError = data?.username?.[0];
      const emailError = data?.email?.[0];
      const firstNameError = data?.first_name?.[0];
      const lastNameError = data?.last_name?.[0];
      const passwordError = data?.password?.[0];
      const detailError = data?.detail || data?.non_field_errors?.[0];

      if (usernameError) createForm.setError('username', { type: 'server', message: usernameError });
      if (emailError) createForm.setError('email', { type: 'server', message: emailError });
      if (firstNameError) createForm.setError('first_name', { type: 'server', message: firstNameError });
      if (lastNameError) createForm.setError('last_name', { type: 'server', message: lastNameError });
      if (passwordError) createForm.setError('password', { type: 'server', message: passwordError });

      pushToast('error', detailError || usernameError || emailError || 'Unable to create user.');
    }
  });

  const openEdit = (user: TenantUser) => {
    setEditingUser(user);
    editForm.reset({
      username: user.username,
      email: user.email,
      first_name: user.first_name,
      last_name: user.last_name,
      is_active: user.is_active,
    });
  };

  const handleEdit = editForm.handleSubmit(async (values) => {
    if (!editingUser) return;

    const normalizedValues = {
      ...values,
      username: values.username.trim(),
      email: values.email.trim(),
    };

    try {
      const updatedUser = await updateMutation.mutateAsync({ id: editingUser.id, payload: normalizedValues });

      // Guard against silent backend behavior where username is treated as read-only.
      if (
        normalizedValues.username !== editingUser.username &&
        updatedUser?.username !== normalizedValues.username
      ) {
        editForm.setError('username', {
          type: 'server',
          message: 'Username was not updated by server. Please enable username updates on backend.',
        });
        pushToast('error', 'Username was not updated.');
        return;
      }

      pushToast('success', 'User updated successfully.');
      setEditingUser(null);
    } catch (err: any) {
      const data = err?.response?.data;
      const usernameError = data?.username?.[0];
      const emailError = data?.email?.[0];
      const firstNameError = data?.first_name?.[0];
      const lastNameError = data?.last_name?.[0];
      const detailError = data?.detail || data?.non_field_errors?.[0];

      if (usernameError) editForm.setError('username', { type: 'server', message: usernameError });
      if (emailError) editForm.setError('email', { type: 'server', message: emailError });
      if (firstNameError) editForm.setError('first_name', { type: 'server', message: firstNameError });
      if (lastNameError) editForm.setError('last_name', { type: 'server', message: lastNameError });

      pushToast('error', detailError || usernameError || emailError || 'Unable to update user.');
    }
  });

  const handleDeactivate = async (user: TenantUser) => {
    try {
      await updateMutation.mutateAsync({ id: user.id, payload: { is_active: false } });
      pushToast('success', `${user.username} deactivated.`);
    } catch {
      pushToast('error', 'Unable to deactivate user.');
    }
  };

  const handleActivate = async (user: TenantUser) => {
    try {
      await updateMutation.mutateAsync({ id: user.id, payload: { is_active: true } });
      pushToast('success', `${user.username} activated.`);
    } catch {
      pushToast('error', 'Unable to activate user.');
    }
  };

  return (
    <>
      <ToastStack toasts={toasts} onDismiss={dismissToast} />
      <SettingsCard title="User Management" subtitle="Manage access for members of your organization.">
        <div className="flex justify-end mb-4">
          <Button type="button" onClick={() => setIsCreateOpen(true)}>
            <Plus className="h-4 w-4 mr-2" />
            Create User
          </Button>
        </div>

        {isLoading ? (
          <SettingsSkeleton />
        ) : users.length === 0 ? (
          <EmptyState title="No users found" description="Create your first tenant user to start assigning roles." />
        ) : (
          <>
            <div className="overflow-auto rounded-xl border border-indigo-500/20">
              <table className="w-full caption-bottom text-sm">
                <thead className={isDark ? 'bg-indigo-950/30' : 'bg-indigo-50/80'}>
                  <tr className="border-b">
                    <th className={`h-12 px-4 text-left align-middle font-medium ${isDark ? 'text-gray-300' : 'text-gray-700'}`}>
                      Name
                    </th>
                    <th className={`h-12 px-4 text-left align-middle font-medium ${isDark ? 'text-gray-300' : 'text-gray-700'}`}>
                      Email
                    </th>
                    <th className={`h-12 px-4 text-left align-middle font-medium ${isDark ? 'text-gray-300' : 'text-gray-700'}`}>
                      Role
                    </th>
                    <th className={`h-12 px-4 text-left align-middle font-medium ${isDark ? 'text-gray-300' : 'text-gray-700'}`}>
                      Status
                    </th>
                    <th className={`h-12 px-4 text-right align-middle font-medium ${isDark ? 'text-gray-300' : 'text-gray-700'}`}>
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {paginatedUsers.map((user) => (
                  <tr key={user.id} className={`border-b transition-colors ${isDark ? 'border-gray-800 hover:bg-gray-800/30' : 'border-gray-200 hover:bg-gray-50'}`}>
                    <td className="p-4 align-middle">
                      <div className="font-medium">{`${user.first_name} ${user.last_name}`.trim() || user.username}</div>
                      <div className={`text-xs font-normal ${isDark ? 'text-gray-400' : 'text-gray-500'}`}>
                        @{user.username}
                      </div>
                    </td>
                    <td className="p-4 align-middle">{user.email}</td>
                    <td className="p-4 align-middle">
                      <span
                        className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                          user.account_type === 'TENANT_OWNER'
                            ? isDark
                              ? 'bg-indigo-500/20 text-indigo-300'
                              : 'bg-indigo-100 text-indigo-700'
                            : isDark
                              ? 'bg-gray-700/50 text-gray-300'
                              : 'bg-gray-100 text-gray-700'
                        }`}
                      >
                        {user.account_type.replace('TENANT_', '')}
                      </span>
                    </td>
                    <td className="p-4 align-middle">
                      <span
                        className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                          user.is_active
                            ? isDark
                              ? 'bg-emerald-500/20 text-emerald-300'
                              : 'bg-emerald-100 text-emerald-700'
                            : isDark
                              ? 'bg-red-500/20 text-red-300'
                              : 'bg-red-100 text-red-700'
                        }`}
                      >
                        {user.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                    <td className="p-4 align-middle">
                      <div className="flex justify-end gap-2">
                        <button
                          type="button"
                          onClick={() => openEdit(user)}
                          className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
                            isDark
                              ? 'bg-indigo-500/20 text-indigo-200 hover:bg-indigo-500/30'
                              : 'bg-indigo-100 text-indigo-700 hover:bg-indigo-200'
                          }`}
                        >
                          Edit
                        </button>
                        {user.account_type !== 'TENANT_OWNER' && user.is_active && (
                          <button
                            type="button"
                            onClick={() => handleDeactivate(user)}
                            className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
                              isDark
                                ? 'bg-red-500/20 text-red-300 hover:bg-red-500/30'
                                : 'bg-red-100 text-red-700 hover:bg-red-200'
                            }`}
                          >
                            Deactivate
                          </button>
                        )}
                        {user.account_type !== 'TENANT_OWNER' && !user.is_active && (
                          <button
                            type="button"
                            onClick={() => handleActivate(user)}
                            className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
                              isDark
                                ? 'bg-emerald-500/20 text-emerald-300 hover:bg-emerald-500/30'
                                : 'bg-emerald-100 text-emerald-700 hover:bg-emerald-200'
                            }`}
                          >
                            Activate
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                  ))}
                  {paginatedUsers.length === 0 && (
                    <tr>
                      <td colSpan={5} className={`text-center py-8 ${isDark ? 'text-gray-400' : 'text-gray-500'}`}>
                        No users found.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>

            {users.length > USERS_PER_PAGE && (
              <div className="mt-4 flex items-center justify-between gap-3">
                <p className={`text-xs ${isDark ? 'text-gray-400' : 'text-gray-500'}`}>
                  Showing {startIndex + 1}-{Math.min(startIndex + USERS_PER_PAGE, users.length)} of {users.length} users
                </p>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                    disabled={currentPage === 1}
                    className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors disabled:cursor-not-allowed ${
                      isDark
                        ? 'bg-gray-800 text-gray-300 hover:bg-gray-700 disabled:opacity-40'
                        : 'bg-gray-100 text-gray-700 hover:bg-gray-200 disabled:opacity-50'
                    }`}
                  >
                    Previous
                  </button>

                  <span className={`text-xs font-medium ${isDark ? 'text-gray-300' : 'text-gray-700'}`}>
                    Page {currentPage} of {totalPages}
                  </span>

                  <button
                    type="button"
                    onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                    disabled={currentPage === totalPages}
                    className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors disabled:cursor-not-allowed ${
                      isDark
                        ? 'bg-gray-800 text-gray-300 hover:bg-gray-700 disabled:opacity-40'
                        : 'bg-gray-100 text-gray-700 hover:bg-gray-200 disabled:opacity-50'
                    }`}
                  >
                    Next
                  </button>
                </div>
              </div>
            )}
          </>
        )}
      </SettingsCard>

      {(isCreateOpen || editingUser) && (
        <div className="fixed inset-0 z-50 flex items-center justify-center">
          <div className="fixed inset-0 bg-black/60 backdrop-blur-sm" onClick={() => { setIsCreateOpen(false); setEditingUser(null); }} />
          <div className={`relative z-50 w-full max-w-2xl rounded-2xl border p-6 shadow-lg ${isDark ? 'bg-gray-950 border-gray-800' : 'bg-white border-gray-200'}`}>
            <button
              type="button"
              onClick={() => { setIsCreateOpen(false); setEditingUser(null); }}
              className={`absolute right-4 top-4 rounded-sm opacity-70 transition-opacity hover:opacity-100 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}
            >
              <span className="text-lg">×</span>
              <span className="sr-only">Close</span>
            </button>

            <div className="mb-6">
              <h3 className={`text-lg font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>
                {editingUser ? 'Edit User' : 'Create New User'}
              </h3>
            </div>

            <form onSubmit={editingUser ? handleEdit : handleCreate} className="space-y-4">
              <div className="grid md:grid-cols-2 gap-4">
                <Input
                  label={editingUser ? 'First Name' : 'First Name *'}
                  error={editingUser ? editForm.formState.errors.first_name?.message : createForm.formState.errors.first_name?.message}
                  {...(editingUser ? editForm.register('first_name') : createForm.register('first_name'))}
                />
                <Input
                  label={editingUser ? 'Last Name' : 'Last Name *'}
                  error={editingUser ? editForm.formState.errors.last_name?.message : createForm.formState.errors.last_name?.message}
                  {...(editingUser ? editForm.register('last_name') : createForm.register('last_name'))}
                />
              </div>

              <Input
                label={editingUser ? 'Email Address' : 'Email Address *'}
                type="email"
                error={editingUser ? editForm.formState.errors.email?.message : createForm.formState.errors.email?.message}
                {...(editingUser ? editForm.register('email') : createForm.register('email'))}
              />

              <Input
                label={editingUser ? 'Username' : 'Username *'}
                error={editingUser ? editForm.formState.errors.username?.message : createForm.formState.errors.username?.message}
                {...(editingUser ? editForm.register('username') : createForm.register('username'))}
              />

              {!editingUser && (
                <Input
                  label="Temporary Password *"
                  type="password"
                  error={createForm.formState.errors.password?.message}
                  {...createForm.register('password')}
                />
              )}

              <div className="pt-4 flex justify-end gap-3">
                <button
                  type="button"
                  onClick={() => { setIsCreateOpen(false); setEditingUser(null); }}
                  className={`px-4 py-2 rounded-lg text-sm font-medium ${isDark ? 'bg-gray-800 text-gray-200' : 'bg-gray-100 text-gray-700'}`}
                >
                  Cancel
                </button>
                <Button type="submit" isLoading={createMutation.isPending || updateMutation.isPending}>
                  {editingUser ? 'Save User' : 'Create User'}
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </>
  );
}
