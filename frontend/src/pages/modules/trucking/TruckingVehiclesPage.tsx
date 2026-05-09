import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { truckingApi } from '@/api/trucking';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';

export function TruckingVehiclesPage() {
  const { isDark } = useTheme();
  const qc = useQueryClient();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('trucking.read');
  const canWrite = isTenantOwner || permissions.includes('trucking.write');

  const [no, setNo] = useState('');
  const [vtype, setVtype] = useState('');

  const q = useQuery({
    queryKey: ['trucking', 'vehicles'],
    queryFn: () => truckingApi.listVehicles(),
    enabled: canRead,
  });

  const mut = useMutation({
    mutationFn: () => truckingApi.createVehicle({ truck_no: no.trim(), vehicle_type: vtype, is_active: true }),
    onSuccess: async () => {
      setNo('');
      setVtype('');
      await qc.invalidateQueries({ queryKey: ['trucking', 'vehicles'] });
    },
  });

  if (!canRead) return <EmptyState title="Permission denied" description="trucking.read required." />;

  const rows = q.data?.results ?? [];

  return (
    <div className="space-y-6">
      <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Vehicles</h2>
      {canWrite && (
        <form
          className={`rounded-xl border p-4 flex flex-wrap gap-3 max-w-2xl ${isDark ? 'border-gray-800' : 'border-gray-200'}`}
          onSubmit={(e) => {
            e.preventDefault();
            if (!no.trim()) return;
            mut.mutate();
          }}
        >
          <Input placeholder="Truck no *" value={no} onChange={(e) => setNo(e.target.value)} />
          <Input placeholder="Vehicle type" value={vtype} onChange={(e) => setVtype(e.target.value)} />
          <Button type="submit">Add</Button>
        </form>
      )}
      {rows.length > 0 && (
        <table className={`w-full text-sm rounded-xl border ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <thead className={isDark ? 'bg-gray-900' : 'bg-gray-50'}>
            <tr>
              <th className="text-left px-4 py-2">Truck no</th>
              <th className="text-left px-4 py-2">Type</th>
              <th className="text-left px-4 py-2">Active</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                <td className="px-4 py-2 font-mono">{r.truck_no}</td>
                <td className="px-4 py-2">{r.vehicle_type}</td>
                <td className="px-4 py-2">{r.is_active ? 'Yes' : 'No'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
