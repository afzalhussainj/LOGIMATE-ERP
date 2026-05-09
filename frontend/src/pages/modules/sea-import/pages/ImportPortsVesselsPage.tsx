import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { seaImportApi } from '@/api/seaImport';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { formatApiError } from '@/utils/apiError';

export function ImportPortsVesselsPage() {
  const { isDark } = useTheme();
  const qc = useQueryClient();
  const { permissions, isTenantOwner } = useAuth();
  const canWrite = isTenantOwner || permissions.includes('sea_import.write');
  const canRead = isTenantOwner || permissions.includes('sea_import.read');

  const [portCode, setPortCode] = useState('');
  const [portName, setPortName] = useState('');
  const [vesselName, setVesselName] = useState('');
  const [imo, setImo] = useState('');

  const ports = useQuery({
    queryKey: ['sea-import', 'ports'],
    queryFn: () => seaImportApi.listPorts({ page_size: 200 }),
    enabled: canRead,
  });

  const vessels = useQuery({
    queryKey: ['sea-import', 'vessels'],
    queryFn: () => seaImportApi.listVessels({ page_size: 200 }),
    enabled: canRead,
  });

  const createPort = useMutation({
    mutationFn: () => seaImportApi.createPort({ code: portCode.trim(), name: portName.trim() }),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['sea-import', 'ports'] });
      setPortCode('');
      setPortName('');
    },
  });

  const createVessel = useMutation({
    mutationFn: () => seaImportApi.createVessel({ name: vesselName.trim(), imo_number: imo.trim() }),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['sea-import', 'vessels'] });
      setVesselName('');
      setImo('');
    },
  });

  if (!canRead) return <EmptyState title="Permission denied" description="No sea import access." />;

  return (
    <div className="grid lg:grid-cols-2 gap-8">
      <div className="space-y-4">
        <h2 className={`text-xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Ports</h2>
        {canWrite && (
          <form
            className="space-y-3"
            onSubmit={(e) => {
              e.preventDefault();
              createPort.mutate();
            }}
          >
            <Input label="UN/Locode or short code" value={portCode} onChange={(e) => setPortCode(e.target.value)} />
            <Input label="Name" value={portName} onChange={(e) => setPortName(e.target.value)} />
            {createPort.isError && <p className="text-red-500 text-xs">{formatApiError(createPort.error)}</p>}
            <Button type="submit" disabled={createPort.isPending || !portCode || !portName}>
              Add port
            </Button>
          </form>
        )}
        <ul className={`text-sm space-y-1 ${isDark ? 'text-gray-300' : 'text-gray-700'}`}>
          {(ports.data?.results ?? []).map((p) => (
            <li key={p.id}>
              <span className="font-mono">{p.code}</span> — {p.name}
            </li>
          ))}
        </ul>
      </div>

      <div className="space-y-4">
        <h2 className={`text-xl font-semibold ${isDark ? 'text-white' : 'text-gray-900'}`}>Vessels</h2>
        {canWrite && (
          <form
            className="space-y-3"
            onSubmit={(e) => {
              e.preventDefault();
              createVessel.mutate();
            }}
          >
            <Input label="Name" value={vesselName} onChange={(e) => setVesselName(e.target.value)} />
            <Input label="IMO (optional)" value={imo} onChange={(e) => setImo(e.target.value)} />
            {createVessel.isError && <p className="text-red-500 text-xs">{formatApiError(createVessel.error)}</p>}
            <Button type="submit" disabled={createVessel.isPending || !vesselName}>
              Add vessel
            </Button>
          </form>
        )}
        <ul className={`text-sm space-y-1 ${isDark ? 'text-gray-300' : 'text-gray-700'}`}>
          {(vessels.data?.results ?? []).map((v) => (
            <li key={v.id}>
              {v.name} {v.imo_number ? <span className="opacity-70">· IMO {v.imo_number}</span> : null}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
