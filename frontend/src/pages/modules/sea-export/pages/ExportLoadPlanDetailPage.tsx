import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { seaExportApi } from '@/api/seaExport';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { formatApiError } from '@/utils/apiError';

export function ExportLoadPlanDetailPage() {
  const { id } = useParams();
  const pk = id ? Number(id) : NaN;
  const { isDark } = useTheme();
  const qc = useQueryClient();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('sea_export.read');
  const canWrite = isTenantOwner || permissions.includes('sea_export.write');

  const [containerId, setContainerId] = useState(0);
  const [sealNo, setSealNo] = useState('');
  const [bookingId, setBookingId] = useState(0);
  const [hblId, setHblId] = useState(0);
  const [cbm, setCbm] = useState('');
  const [weight, setWeight] = useState('');
  const [pkgs, setPkgs] = useState('');
  const [remarks, setRemarks] = useState('');

  const plan = useQuery({
    queryKey: ['sea-export', 'load-plan', pk],
    queryFn: () => seaExportApi.getLoadPlan(pk),
    enabled: canRead && Number.isFinite(pk),
  });

  const lines = useQuery({
    queryKey: ['sea-export', 'load-plan-lines', pk],
    queryFn: () => seaExportApi.listLoadPlanLines({ load_plan: pk }),
    enabled: canRead && Number.isFinite(pk),
  });

  const containers = useQuery({
    queryKey: ['sea-export', 'containers', 'allocation'],
    queryFn: () => seaExportApi.listContainers({ page_size: 500 }),
    enabled: canWrite && Number.isFinite(pk),
  });

  const bookings = useQuery({
    queryKey: ['sea-export', 'bookings', 'allocation'],
    queryFn: () => seaExportApi.listBookings({ page_size: 200 }),
    enabled: canWrite && Number.isFinite(pk),
  });

  const hbls = useQuery({
    queryKey: ['sea-export', 'hbls', 'allocation', plan.data?.mbl],
    queryFn: () => seaExportApi.listHbls({ mbl: plan.data!.mbl!, page_size: 200 }),
    enabled: canWrite && !!plan.data?.mbl,
  });

  const addLine = useMutation({
    mutationFn: () =>
      seaExportApi.createLoadPlanLine({
        load_plan: pk,
        container: containerId,
        seal_no: sealNo.trim(),
        booking: bookingId > 0 ? bookingId : null,
        hbl: hblId > 0 ? hblId : null,
        allocated_cbm: cbm.trim() || '0',
        allocated_weight_kg: weight.trim() || undefined,
        allocated_packages: pkgs.trim() ? Number(pkgs) : undefined,
        remarks: remarks.trim(),
      }),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['sea-export', 'load-plan-lines', pk] });
      setSealNo('');
      setCbm('');
      setWeight('');
      setPkgs('');
      setRemarks('');
    },
  });

  const delLine = useMutation({
    mutationFn: (lineId: number) => seaExportApi.deleteLoadPlanLine(lineId),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['sea-export', 'load-plan-lines', pk] });
    },
  });

  if (!canRead) return <EmptyState title="Permission denied" description="No sea export access." />;
  if (!Number.isFinite(pk)) return <EmptyState title="Invalid load plan" description="Check the URL." />;

  if (plan.isLoading) return <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>;
  if (plan.isError || !plan.data) return <p className="text-red-500 text-sm">Not found.</p>;

  const p = plan.data;
  const grid = lines.data?.results ?? [];

  return (
    <div className="space-y-8">
      <div>
        <h2 className={`text-2xl font-semibold font-mono ${isDark ? 'text-white' : 'text-gray-900'}`}>{p.transaction_no}</h2>
        <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          Sailing {p.sailing_date ?? '—'} · MBL id {p.mbl ?? '—'}{' '}
          {p.mbl ? (
            <Link className="text-sky-500 hover:underline ml-2" to={`/app/sea-export/operations/mbls/${p.mbl}`}>
              Open MBL
            </Link>
          ) : null}
        </p>
      </div>

      <div className={`rounded-xl border p-4 ${isDark ? 'border-gray-700 bg-gray-950/30' : 'border-gray-200 bg-gray-50'}`}>
        <h3 className={`font-semibold mb-2 ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>Allocation extension point</h3>
        <p className={`text-sm ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          Rows tie physical containers to booking/HBL cargo with CBM / weight / packages caps enforced server-side against declared HBL
          volume. A future release can plug stowage coordinates or bay visualization without changing this persistence shape.
        </p>
      </div>

      <section>
        <h3 className={`font-semibold mb-3 ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>Allocation grid</h3>
        <div className={`rounded-xl border overflow-x-auto ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
          <table className="w-full text-sm min-w-[720px]">
            <thead className={isDark ? 'bg-gray-900 text-gray-300' : 'bg-gray-50 text-gray-700'}>
              <tr>
                <th className="text-left px-3 py-2">Container</th>
                <th className="text-left px-3 py-2">Seal</th>
                <th className="text-left px-3 py-2">Booking</th>
                <th className="text-left px-3 py-2">HBL</th>
                <th className="text-right px-3 py-2">CBM</th>
                <th className="text-right px-3 py-2">Kg</th>
                <th className="text-right px-3 py-2">Pkgs</th>
                {canWrite && <th className="text-right px-3 py-2"> </th>}
              </tr>
            </thead>
            <tbody>
              {grid.map((ln) => (
                <tr key={ln.id} className={`border-t ${isDark ? 'border-gray-800' : 'border-gray-100'}`}>
                  <td className="px-3 py-2 font-mono">{ln.container}</td>
                  <td className="px-3 py-2">{ln.seal_no}</td>
                  <td className="px-3 py-2">{ln.booking ?? '—'}</td>
                  <td className="px-3 py-2">{ln.hbl ?? '—'}</td>
                  <td className="px-3 py-2 text-right">{ln.allocated_cbm}</td>
                  <td className="px-3 py-2 text-right">{ln.allocated_weight_kg ?? '—'}</td>
                  <td className="px-3 py-2 text-right">{ln.allocated_packages ?? '—'}</td>
                  {canWrite && (
                    <td className="px-3 py-2 text-right">
                      <button type="button" className="text-red-500 hover:underline text-xs" onClick={() => delLine.mutate(ln.id)}>
                        Remove
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {canWrite && (
        <section className={`rounded-xl border p-4 space-y-3 max-w-3xl ${isDark ? 'border-gray-700' : 'border-gray-200'}`}>
          <h3 className={`font-semibold ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>Add allocation line</h3>
          <div className="grid sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs mb-1">Container</label>
              <select
                className="w-full border rounded-lg px-3 py-2 bg-white text-gray-900 text-sm"
                value={containerId}
                onChange={(e) => setContainerId(Number(e.target.value))}
              >
                <option value={0}>Select</option>
                {(containers.data?.results ?? []).map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.container_no} (HBL {c.hbl_no ?? c.hbl})
                  </option>
                ))}
              </select>
            </div>
            <Input label="Seal override" value={sealNo} onChange={(e) => setSealNo(e.target.value)} />
            <div>
              <label className="block text-xs mb-1">Booking (optional)</label>
              <select
                className="w-full border rounded-lg px-3 py-2 bg-white text-gray-900 text-sm"
                value={bookingId}
                onChange={(e) => setBookingId(Number(e.target.value))}
              >
                <option value={0}>—</option>
                {(bookings.data?.results ?? []).map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.booking_no}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs mb-1">HBL (optional)</label>
              <select
                className="w-full border rounded-lg px-3 py-2 bg-white text-gray-900 text-sm"
                value={hblId}
                onChange={(e) => setHblId(Number(e.target.value))}
              >
                <option value={0}>—</option>
                {(hbls.data?.results ?? []).map((h) => (
                  <option key={h.id} value={h.id}>
                    {h.hbl_no}
                  </option>
                ))}
              </select>
            </div>
            <Input label="Allocated CBM" value={cbm} onChange={(e) => setCbm(e.target.value)} />
            <Input label="Weight kg" value={weight} onChange={(e) => setWeight(e.target.value)} />
            <Input label="Packages" value={pkgs} onChange={(e) => setPkgs(e.target.value)} />
          </div>
          <Input label="Remarks" value={remarks} onChange={(e) => setRemarks(e.target.value)} />
          {addLine.isError && <p className="text-red-500 text-sm">{formatApiError(addLine.error)}</p>}
          <Button type="button" disabled={addLine.isPending || containerId <= 0} onClick={() => addLine.mutate()}>
            Add line
          </Button>
        </section>
      )}
    </div>
  );
}
