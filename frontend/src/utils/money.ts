/**
 * Format API decimal strings without floating-point rounding issues.
 */
export function formatDecimalQuant(value: string | number | null | undefined, fractionDigits = 2): string {
  if (value === null || value === undefined || value === '') return '—';
  const raw = String(value).trim();
  const negative = raw.startsWith('-');
  const body = negative ? raw.slice(1) : raw;
  const [intRaw, fracRaw = ''] = body.split('.');
  const intPart = intRaw.replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  const frac =
    fractionDigits === 0 ? '' : `.${(fracRaw + '0'.repeat(fractionDigits)).slice(0, fractionDigits)}`;
  return `${negative ? '-' : ''}${intPart}${frac}`;
}
