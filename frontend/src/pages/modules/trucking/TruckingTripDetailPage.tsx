import { useEffect, useMemo, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import axios from 'axios';
import { opfinanceApi } from '@/api/opfinance';
import { truckingApi } from '@/api/trucking';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { EmptyState } from '@/pages/settings/SettingsShared';
import { useTheme } from '@/hooks/useTheme';
import { useAuth } from '@/hooks/useAuth';
import { formatApiError } from '@/utils/apiError';
import type { TruckingTripStatus } from '@/types/trucking';

const STATUS_ORDER: TruckingTripStatus[] = [
  'assigned',
  'picked_up',
  'in_transit',
  'delivered',
  'completed',
];

function toDatetimeLocal(iso: string | null): string {
  if (!iso) return '';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

function fromDatetimeLocal(s: string): string | null {
  const t = s.trim();
  if (!t) return null;
  const d = new Date(t);
  if (Number.isNaN(d.getTime())) return null;
  return d.toISOString();
}

export function TruckingTripDetailPage() {
  const { id } = useParams();
  const tripId = id ? Number(id) : NaN;
  const { isDark } = useTheme();
  const qc = useQueryClient();
  const { permissions, isTenantOwner } = useAuth();
  const canRead = isTenantOwner || permissions.includes('trucking.read');
  const canWrite = isTenantOwner || permissions.includes('trucking.write');
  const canReadExpenses = isTenantOwner || permissions.includes('opfinance.expense.read');
  const canReadInvoices = isTenantOwner || permissions.includes('opfinance.invoice.read');
  const canWriteExpense = isTenantOwner || permissions.includes('opfinance.expense.write');
  const canWriteInvoice = isTenantOwner || permissions.includes('opfinance.invoice.write');

  const [transitionNote, setTransitionNote] = useState('');
  const [transitionErr, setTransitionErr] = useState<string | null>(null);
  const [saveErr, setSaveErr] = useState<string | null>(null);
  const [deliveryErr, setDeliveryErr] = useState<string | null>(null);

  const tripQ = useQuery({
    queryKey: ['trucking', 'trip', tripId],
    queryFn: () => truckingApi.getTrip(tripId),
    enabled: canRead && Number.isFinite(tripId),
  });

  const deliveryQ = useQuery({
    queryKey: ['trucking', 'delivery', tripId],
    queryFn: async () => {
      try {
        return await truckingApi.getDeliveryConfirmation(tripId);
      } catch (e) {
        if (axios.isAxiosError(e) && e.response?.status === 404) return null;
        throw e;
      }
    },
    enabled: canRead && Number.isFinite(tripId),
  });

  const expensesQ = useQuery({
    queryKey: ['opfinance', 'expenses', 'trucking_trip', tripId],
    queryFn: () => opfinanceApi.listExpenses({ trucking_trip: tripId, page_size: 50 }),
    enabled: canReadExpenses && Number.isFinite(tripId),
  });

  const invoicesQ = useQuery({
    queryKey: ['opfinance', 'invoices', 'trucking_trip', tripId],
    queryFn: () => opfinanceApi.listInvoices({ trucking_trip: tripId, page_size: 50 }),
    enabled: canReadInvoices && Number.isFinite(tripId),
  });

  const trip = tripQ.data;
  const nextStatus = useMemo(() => {
    if (!trip) return null;
    const i = STATUS_ORDER.indexOf(trip.status);
    if (i < 0 || i >= STATUS_ORDER.length - 1) return null;
    return STATUS_ORDER[i + 1];
  }, [trip]);

  const transitionMut = useMutation({
    mutationFn: async () => {
      if (!trip || !nextStatus) return;
      return truckingApi.transitionTrip(trip.id, { to_status: nextStatus, note: transitionNote.trim() || undefined });
    },
    onSuccess: async () => {
      setTransitionNote('');
      setTransitionErr(null);
      await qc.invalidateQueries({ queryKey: ['trucking', 'trip', tripId] });
      await qc.invalidateQueries({ queryKey: ['trucking', 'trips'] });
    },
    onError: (e: unknown) => setTransitionErr(formatApiError(e)),
  });

  const [plannedDisp, setPlannedDisp] = useState('');
  const [actualDisp, setActualDisp] = useState('');
  const [plannedDel, setPlannedDel] = useState('');
  const [actualDel, setActualDel] = useState('');
  const [distanceKm, setDistanceKm] = useState('');
  const [fromCode, setFromCode] = useState('');
  const [toCode, setToCode] = useState('');
  const [notes, setNotes] = useState('');

  useEffect(() => {
    if (!trip) return;
    setPlannedDisp(toDatetimeLocal(trip.planned_dispatch_at));
    setActualDisp(toDatetimeLocal(trip.actual_dispatch_at));
    setPlannedDel(toDatetimeLocal(trip.planned_delivery_at));
    setActualDel(toDatetimeLocal(trip.actual_delivery_at));
    setDistanceKm(trip.distance_km ?? '');
    setFromCode(trip.from_location_code ?? '');
    setToCode(trip.to_location_code ?? '');
    setNotes(trip.notes ?? '');
  }, [trip]);

  const patchMut = useMutation({
    mutationFn: () =>
      truckingApi.patchTrip(tripId, {
        planned_dispatch_at: fromDatetimeLocal(plannedDisp),
        actual_dispatch_at: fromDatetimeLocal(actualDisp),
        planned_delivery_at: fromDatetimeLocal(plannedDel),
        actual_delivery_at: fromDatetimeLocal(actualDel),
        distance_km: distanceKm.trim() || null,
        from_location_code: fromCode.trim(),
        to_location_code: toCode.trim(),
        notes: notes.trim(),
      }),
    onSuccess: async () => {
      setSaveErr(null);
      await qc.invalidateQueries({ queryKey: ['trucking', 'trip', tripId] });
    },
    onError: (e: unknown) => setSaveErr(formatApiError(e)),
  });

  const [recvName, setRecvName] = useState('');
  const [recvRemarks, setRecvRemarks] = useState('');
  const [sigRef, setSigRef] = useState('');

  useEffect(() => {
    if (deliveryQ.isLoading) return;
    const d = deliveryQ.data;
    if (!d) {
      setRecvName('');
      setRecvRemarks('');
      setSigRef('');
      return;
    }
    setRecvName(d.receiver_name ?? '');
    setRecvRemarks(d.remarks ?? '');
    setSigRef(d.signature_reference ?? '');
  }, [deliveryQ.data, deliveryQ.isLoading]);

  const saveDeliveryMut = useMutation({
    mutationFn: async () => {
      if (!Number.isFinite(tripId)) throw new Error('Invalid trip');
      const payload = {
        trip: tripId,
        receiver_name: recvName.trim(),
        remarks: recvRemarks.trim(),
        signature_reference: sigRef.trim(),
      };
      if (deliveryQ.data) {
        return truckingApi.patchDeliveryConfirmation(tripId, payload);
      }
      return truckingApi.createDeliveryConfirmation(payload);
    },
    onSuccess: async () => {
      setDeliveryErr(null);
      await qc.invalidateQueries({ queryKey: ['trucking', 'delivery', tripId] });
    },
    onError: (e: unknown) => setDeliveryErr(formatApiError(e)),
  });

  if (!canRead) return <EmptyState title="Permission denied" description="trucking.read required." />;
  if (!Number.isFinite(tripId)) return <EmptyState title="Invalid trip" description="" />;
  if (tripQ.isLoading) return <p className={isDark ? 'text-gray-400' : 'text-gray-600'}>Loading…</p>;
  if (tripQ.isError || !trip) return <EmptyState title="Trip not found" description="" />;

  const history = [...(trip.status_history ?? [])].sort(
    (a, b) => new Date(a.created_at).getTime() - new Date(b.created_at).getTime()
  );

  const expenseRows = expensesQ.data?.results ?? [];
  const invoiceRows = invoicesQ.data?.results ?? [];

  const finNewExpense = `/app/opfinance/expenses/new?job=${trip.job}&trucking_trip=${trip.id}`;
  const finNewInvoice = `/app/opfinance/invoices/new?job=${trip.job}&trucking_trip=${trip.id}&customer_party=${trip.customer_party}`;

  return (
    <div className="space-y-8 max-w-4xl">
      <div>
        <Link to="/app/trucking/trips" className="text-sm text-indigo-500 hover:underline">
          ← Trips
        </Link>
        <h2 className={`mt-2 text-2xl font-semibold font-mono ${isDark ? 'text-white' : 'text-gray-900'}`}>
          {trip.trip_no}
        </h2>
        <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          Job {trip.job_no} · Container {trip.container_no} · {trip.status_display || trip.status}
        </p>
      </div>

      <section className={`rounded-xl border p-4 ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
        <h3 className={`text-sm font-semibold mb-3 ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>Status</h3>
        {canWrite && nextStatus && (
          <div className="flex flex-wrap gap-3 items-end">
            <div className="flex-1 min-w-[200px]">
              <label className="block text-xs mb-1">Advance to next step</label>
              <p className={`text-sm mb-2 ${isDark ? 'text-gray-300' : 'text-gray-700'}`}>
                Next: <span className="font-medium capitalize">{nextStatus.replace(/_/g, ' ')}</span>
              </p>
              <Input
                placeholder="Optional note (stored on history)"
                value={transitionNote}
                onChange={(e) => setTransitionNote(e.target.value)}
              />
            </div>
            <Button
              type="button"
              onClick={() => transitionMut.mutate()}
              isLoading={transitionMut.isPending}
              disabled={!nextStatus}
            >
              Transition
            </Button>
          </div>
        )}
        {transitionErr && <p className="text-red-500 text-sm mt-2">{transitionErr}</p>}
        {!nextStatus && <p className={`text-sm ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>Terminal status reached.</p>}
      </section>

      <section className={`rounded-xl border p-4 ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
        <h3 className={`text-sm font-semibold mb-3 ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>Timeline</h3>
        {history.length === 0 && <p className={`text-sm ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>No transitions yet.</p>}
        <ul className="space-y-2">
          {history.map((h) => (
            <li key={h.id} className={`text-sm border-l-2 pl-3 ${isDark ? 'border-indigo-700 text-gray-300' : 'border-indigo-300 text-gray-800'}`}>
              <span className="font-mono text-xs text-gray-500">{new Date(h.created_at).toLocaleString()}</span>
              <div>
                <span className="capitalize">{h.from_status.replace(/_/g, ' ')}</span>
                {' → '}
                <span className="capitalize font-medium">{h.to_status.replace(/_/g, ' ')}</span>
                {h.note ? <span className="text-gray-500"> — {h.note}</span> : null}
              </div>
            </li>
          ))}
        </ul>
      </section>

      <section className={`rounded-xl border p-4 ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
        <h3 className={`text-sm font-semibold mb-3 ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>Planned vs actual</h3>
        <div className="grid md:grid-cols-2 gap-4">
          <label className="flex flex-col gap-1 text-xs">
            Planned dispatch
            <Input
              type="datetime-local"
              value={plannedDisp}
              onChange={(e) => setPlannedDisp(e.target.value)}
              disabled={!canWrite}
            />
          </label>
          <label className="flex flex-col gap-1 text-xs">
            Actual dispatch
            <Input
              type="datetime-local"
              value={actualDisp}
              onChange={(e) => setActualDisp(e.target.value)}
              disabled={!canWrite}
            />
          </label>
          <label className="flex flex-col gap-1 text-xs">
            Planned delivery
            <Input
              type="datetime-local"
              value={plannedDel}
              onChange={(e) => setPlannedDel(e.target.value)}
              disabled={!canWrite}
            />
          </label>
          <label className="flex flex-col gap-1 text-xs">
            Actual delivery
            <Input
              type="datetime-local"
              value={actualDel}
              onChange={(e) => setActualDel(e.target.value)}
              disabled={!canWrite}
            />
          </label>
        </div>
        <div className="grid md:grid-cols-2 gap-4 mt-4">
          <Input label="Distance (km)" value={distanceKm} onChange={(e) => setDistanceKm(e.target.value)} disabled={!canWrite} />
          <Input label="From location code" value={fromCode} onChange={(e) => setFromCode(e.target.value)} disabled={!canWrite} />
          <Input label="To location code" value={toCode} onChange={(e) => setToCode(e.target.value)} disabled={!canWrite} />
          <div className="md:col-span-2">
            <Input label="Notes" value={notes} onChange={(e) => setNotes(e.target.value)} disabled={!canWrite} />
          </div>
        </div>
        {canWrite && (
          <div className="mt-4">
            {saveErr && <p className="text-red-500 text-sm mb-2">{saveErr}</p>}
            <Button type="button" onClick={() => patchMut.mutate()} isLoading={patchMut.isPending}>
              Save schedule & route
            </Button>
          </div>
        )}
      </section>

      <section className={`rounded-xl border p-4 ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
        <h3 className={`text-sm font-semibold mb-3 ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>Delivery confirmation</h3>
        {!canWrite && <p className="text-sm text-gray-500">Read-only.</p>}
        {canWrite && (
          <div className="space-y-3 max-w-lg">
            <Input label="Receiver name" value={recvName} onChange={(e) => setRecvName(e.target.value)} />
            <label className="flex flex-col gap-1 text-xs">
              Remarks
              <textarea
                className="rounded-lg border border-gray-300 dark:border-gray-700 bg-white dark:bg-gray-950 px-3 py-2 text-sm min-h-[80px]"
                value={recvRemarks}
                onChange={(e) => setRecvRemarks(e.target.value)}
              />
            </label>
            <Input
              label="Signature reference"
              value={sigRef}
              onChange={(e) => setSigRef(e.target.value)}
              placeholder="POD ref / signature file id"
            />
            {deliveryErr && <p className="text-red-500 text-sm">{deliveryErr}</p>}
            <Button type="button" onClick={() => saveDeliveryMut.mutate()} isLoading={saveDeliveryMut.isPending}>
              {deliveryQ.data ? 'Update confirmation' : 'Create confirmation'}
            </Button>
          </div>
        )}
      </section>

      <section className={`rounded-xl border p-4 ${isDark ? 'border-gray-800' : 'border-gray-200'}`}>
        <div className="flex flex-wrap justify-between gap-3 mb-3">
          <h3 className={`text-sm font-semibold ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>Operational finance</h3>
          {(canWriteExpense || canWriteInvoice) && (
            <div className="flex gap-2">
              {canWriteExpense && (
                <Link to={finNewExpense}>
                  <Button type="button" variant="secondary">
                    New expense
                  </Button>
                </Link>
              )}
              {canWriteInvoice && (
                <Link to={finNewInvoice}>
                  <Button type="button" variant="secondary">
                    New invoice
                  </Button>
                </Link>
              )}
            </div>
          )}
        </div>
        {!canReadExpenses && !canReadInvoices && (
          <p className="text-sm text-gray-500">Operational finance read permissions required to list trip-linked documents.</p>
        )}
        {(canReadExpenses || canReadInvoices) && (
          <div className="grid md:grid-cols-2 gap-6">
            <div>
              <h4 className="text-xs font-semibold uppercase mb-2 text-gray-500">Expenses</h4>
              {!canReadExpenses && <p className="text-sm text-gray-500">No permission to list expenses.</p>}
              {canReadExpenses && expensesQ.isLoading && <p className="text-sm text-gray-500">Loading…</p>}
              {canReadExpenses && expenseRows.length === 0 && !expensesQ.isLoading && (
                <p className="text-sm text-gray-500">None linked.</p>
              )}
              {canReadExpenses && (
                <ul className="space-y-1">
                  {expenseRows.map((x) => (
                    <li key={x.id}>
                      <Link to={`/app/opfinance/expenses/${x.id}`} className="text-indigo-500 hover:underline text-sm font-mono">
                        {x.expense_no}
                      </Link>
                      <span className={`text-xs ml-2 ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>{x.status}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
            <div>
              <h4 className="text-xs font-semibold uppercase mb-2 text-gray-500">Invoices</h4>
              {!canReadInvoices && <p className="text-sm text-gray-500">No permission to list invoices.</p>}
              {canReadInvoices && invoicesQ.isLoading && <p className="text-sm text-gray-500">Loading…</p>}
              {canReadInvoices && invoiceRows.length === 0 && !invoicesQ.isLoading && (
                <p className="text-sm text-gray-500">None linked.</p>
              )}
              {canReadInvoices && (
                <ul className="space-y-1">
                  {invoiceRows.map((x) => (
                    <li key={x.id}>
                      <Link to={`/app/opfinance/invoices/${x.id}`} className="text-indigo-500 hover:underline text-sm font-mono">
                        {x.invoice_no}
                      </Link>
                      <span className={`text-xs ml-2 ${isDark ? 'text-gray-500' : 'text-gray-600'}`}>{x.status}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
