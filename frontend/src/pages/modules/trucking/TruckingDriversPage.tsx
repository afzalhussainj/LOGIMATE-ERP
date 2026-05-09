import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { truckingApi } from '@/api/trucking';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';

export function TruckingDriversPage() {
  const { isDark } = useTheme();
  const qc = useQueryClient();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('trucking.read');
  const canWrite = isTenantOwner || permissions.includes('trucking.write');

  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');

  const q = useQuery({
    queryKey: ['trucking', 'drivers'],
    queryFn: () => truckingApi.listDrivers(),
    enabled: canRead,
  });

  const mut = useMutation({
    mutationFn: () => truckingApi.createDriver({ full_name: name.trim(), phone, is_active: true }),
    onSuccess: async () => {
      setName('');
      setPhone('');
      await qc.invalidateQueries({ queryKey: ['trucking', 'drivers'] });
    },
  });

  if (!canRead) return <EmptyState title="Permission denied" description="trucking.read required." />;

  const rows = q.data?.results ?? [];

  return (
    <div className="space-y-6">
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Drivers</h2>
      <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>One driver is assigned per trip.</p>
      {canWrite && (
        <form
          className={`rounded-xl border p-4 flex flex-wrap gap-3 max-w-2xl ${isDark ? 'border-gray-800' : 'border-gray-200'}`}
          onSubmit={(e) => {
            e.preventDefault();
            if (!name.trim()) return;
            mut.mutate();
          }}
        >
          <Input placeholder="Full name *" value={name} onChange={(e) => setName(e.target.value)} />
          <Input placeholder="Phone" value={phone} onChange={(e) => setPhone(e.target.value)} />
          <Button type="submit">Add</Button>
        </form>
      )}
      {rows.length > 0 && (
        <table className={`w-full text-sm rounded-xl border ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <thead className={isDark ? 'bg-gray-900' : 'bg-gray-50'}>
            <tr>
              <th className="text-left px-4 py-2">Name</th>
              <th className="text-left px-4 py-2">Phone</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                <td className="px-4 py-2">{r.full_name}</td>
                <td className="px-4 py-2">{r.phone}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
