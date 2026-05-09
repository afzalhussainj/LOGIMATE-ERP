import type { AxiosError } from 'axios';

/** Flatten common Django REST Framework error payloads for UI toasts. */
export function formatApiError(error: unknown): string {
  const ax = error as AxiosError<{ detail?: unknown; lines?: unknown; voucher_date?: unknown }>;
  const data = ax.response?.data;
  if (!data || typeof data !== 'object') {
    return ax.message || 'Request failed.';
  }
  const chunks: string[] = [];

  const pushVal = (v: unknown) => {
    if (v === undefined || v === null) return;
    if (typeof v === 'string') chunks.push(v);
    else if (Array.isArray(v)) v.forEach(pushVal);
    else if (typeof v === 'object')
      Object.values(v as Record<string, unknown>).forEach(pushVal);
  };

  pushVal((data as { detail?: unknown }).detail);
  pushVal((data as { lines?: unknown }).lines);
  pushVal((data as { voucher_date?: unknown }).voucher_date);
  pushVal((data as { status?: unknown }).status);

  if (chunks.length) return chunks.join(' ');
  try {
    return JSON.stringify(data);
  } catch {
    return 'Request failed.';
  }
}
