import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { warehouseApi } from '@/api/warehouse';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';

export function WarehouseLocationsPage() {
  const { isDark } = useTheme();
  const qc = useQueryClient();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('warehouse.read');
  const canWrite = isTenantOwner || permissions.includes('warehouse.write');

  const [code, setCode] = useState('');
  const [rack, setRack] = useState('');
  const [zone, setZone] = useState('');
  const [area, setArea] = useState('');

  const q = useQuery({
    queryKey: ['warehouse', 'locations'],
    queryFn: () => warehouseApi.listLocations(),
    enabled: canRead,
  });

  const createMut = useMutation({
    mutationFn: () =>
      warehouseApi.createLocation({
        location_code: code.trim(),
        rack,
        zone,
        area,
        is_active: true,
      }),
    onSuccess: async () => {
      setCode('');
      setRack('');
      setZone('');
      setArea('');
      await qc.invalidateQueries({ queryKey: ['warehouse', 'locations'] });
    },
  });

  const deleteMut = useMutation({
    mutationFn: (id: number) => warehouseApi.deleteLocation(id),
    onSuccess: async () => qc.invalidateQueries({ queryKey: ['warehouse', 'locations'] }),
  });

  if (!canRead) {
    return <EmptyState title="Permission denied" description="You need warehouse.read to view locations." />;
  }

  const rows = q.data?.results ?? [];

  return (
    <div className="space-y-6">
      <div>
        <h2 className={`text-2xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Locations</h2>
        <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          Predefined racks, zones, and areas for put-away and picking.
        </p>
      </div>

      {canWrite && (
        <form
          className={`rounded-xl border p-4 space-y-3 max-w-xl ${isDark ? 'border-gray-800' : 'border-gray-200'}`}
          onSubmit={(e) => {
            e.preventDefault();
            if (!code.trim()) return;
            createMut.mutate();
          }}
        >
          <p className={`text-sm font-medium ${isDark ? 'text-gray-300' : 'text-gray-800'}`}>New location</p>
          <div className="grid grid-cols-2 gap-3">
            <Input placeholder="Location code *" value={code} onChange={(e) => setCode(e.target.value)} />
            <Input placeholder="Rack" value={rack} onChange={(e) => setRack(e.target.value)} />
            <Input placeholder="Zone" value={zone} onChange={(e) => setZone(e.target.value)} />
            <Input placeholder="Area" value={area} onChange={(e) => setArea(e.target.value)} />
          </div>
          <Button type="submit" disabled={createMut.isPending}>
            Save location
          </Button>
        </form>
      )}

      {q.isLoading && <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>}
      {rows.length === 0 && !q.isLoading && <EmptyState title="No locations" description="Create your first bin or rack address." />}

      {rows.length > 0 && (
        <div className={`rounded-xl border overflow-hidden ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <table className="w-full text-sm">
            <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
              <tr>
                <th className="text-left px-4 py-3">Code</th>
                <th className="text-left px-4 py-3">Rack</th>
                <th className="text-left px-4 py-3">Zone</th>
                <th className="text-left px-4 py-3">Area</th>
                <th className="text-left px-4 py-3">Active</th>
                {canWrite && <th className="text-right px-4 py-3"> </th>}
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                  <td className="px-4 py-3 font-mono">{row.location_code}</td>
                  <td className="px-4 py-3">{row.rack}</td>
                  <td className="px-4 py-3">{row.zone}</td>
                  <td className="px-4 py-3">{row.area}</td>
                  <td className="px-4 py-3">{row.is_active ? 'Yes' : 'No'}</td>
                  {canWrite && (
                    <td className="px-4 py-3 text-right">
                      <button
                        type="button"
                        className="text-red-500 hover:underline text-xs"
                        onClick={() => {
                          if (confirm(`Delete ${row.location_code}?`)) deleteMut.mutate(row.id);
                        }}
                      >
                        Delete
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
