/** Shared dashboard formatting helpers (browser-safe). */

export function formatWhen(iso: string | null | undefined, timeZone?: string | null): string {
  if (!iso) return '—';
  try {
    return new Intl.DateTimeFormat(undefined, {
      dateStyle: 'medium',
      timeStyle: 'short',
      timeZone: timeZone || undefined
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}

export function formatDuration(seconds: number | null | undefined): string {
  if (seconds == null || Number.isNaN(seconds)) return '—';
  const s = Math.max(0, Math.round(seconds));
  const m = Math.floor(s / 60);
  const r = s % 60;
  if (m === 0) return `${r}s`;
  return `${m}m ${r.toString().padStart(2, '0')}s`;
}

export function displayPhone(value: string | null | undefined): string {
  if (!value) return '—';
  const digits = value.replace(/\D/g, '');
  if (digits.length === 11 && digits.startsWith('1')) {
    return `(${digits.slice(1, 4)}) ${digits.slice(4, 7)}-${digits.slice(7)}`;
  }
  return value;
}

export function titleCase(value: string | null | undefined): string {
  if (!value) return '—';
  return value.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
}

export function statusTone(status: string | null | undefined): string {
  const s = (status || '').toLowerCase();
  if (['confirmed', 'active', 'analyzed', 'ended', 'synced', 'sent', 'granted'].includes(s)) {
    return 'bg-teal-50 text-teal-900';
  }
  if (['failed', 'error', 'canceled', 'denied', 'lost'].includes(s)) {
    return 'bg-red-50 text-red-800';
  }
  if (['started', 'in_progress', 'pending', 'incomplete', 'test'].includes(s)) {
    return 'bg-amber-50 text-amber-900';
  }
  return 'bg-slate-100 text-slate-700';
}
