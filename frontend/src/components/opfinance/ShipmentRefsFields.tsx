import { Input } from '@/components/ui/Input';
import { useTheme } from '@/hooks/useTheme';

export interface ShipmentRefStrings {
  hawb: string;
  hbl: string;
  mawb: string;
  mbl: string;
}

export const emptyShipmentRefs = (): ShipmentRefStrings => ({
  hawb: '',
  hbl: '',
  mawb: '',
  mbl: '',
});

/** Optional shipment reference inputs (stored as JSON keys on the document). */
export function ShipmentRefsFields({
  value,
  onChange,
}: {
  value: ShipmentRefStrings;
  onChange: (next: ShipmentRefStrings) => void;
}) {
  const { isDark } = useTheme();

  const field = (key: keyof ShipmentRefStrings, label: string) => (
    <Input
      label={label}
      value={value[key]}
      onChange={(e) => onChange({ ...value, [key]: e.target.value })}
      placeholder="optional"
    />
  );

  return (
    <div className="space-y-2">
      <p className={`text-sm font-medium ${isDark ? 'text-gray-300' : 'text-gray-800'}`}>Shipment references</p>
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
        {field('hawb', 'HAWB')}
        {field('hbl', 'HBL')}
        {field('mawb', 'MAWB')}
        {field('mbl', 'MBL / container ref')}
      </div>
    </div>
  );
}

export function shipmentRefsToPayload(v: ShipmentRefStrings): Record<string, string> {
  const out: Record<string, string> = {};
  (Object.entries(v) as [keyof ShipmentRefStrings, string][]).forEach(([k, s]) => {
    const t = s.trim();
    if (t) out[k] = t;
  });
  return out;
}

export function shipmentRefsFromRecord(rec?: Record<string, string> | null): ShipmentRefStrings {
  const base = emptyShipmentRefs();
  if (!rec || typeof rec !== 'object') return base;
  return {
    hawb: String(rec.hawb ?? ''),
    hbl: String(rec.hbl ?? ''),
    mawb: String(rec.mawb ?? ''),
    mbl: String(rec.mbl ?? ''),
  };
}
