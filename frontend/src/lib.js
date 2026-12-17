export const RISKS = ['Consistent', 'Improving', 'At Risk', 'Decaying', 'Inactive'];
export const RISK_COLOR = {
  Consistent: 'var(--ok)', Improving: 'var(--up)', 'At Risk': 'var(--warn)',
  Decaying: 'var(--bad)', Inactive: 'var(--dead)',
};

// The API sends naive UTC timestamps; add the Z so the browser doesn't read them as local time.
export const parseUtc = (iso) => new Date(/Z$|[+-]\d\d:\d\d$/.test(iso) ? iso : iso + 'Z');
export const fmtDate = (iso) =>
  iso ? parseUtc(iso).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' }) : '—';
export const fmtDateTime = (iso) =>
  iso ? parseUtc(iso).toLocaleString(undefined, { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }) : 'never';

export function ago(iso) {
  if (!iso) return 'never';
  const days = Math.floor((Date.now() - parseUtc(iso).getTime()) / 86400000);
  if (days <= 0) return 'today';
  if (days === 1) return 'yesterday';
  return `${days}d ago`;
}
export const pct = (x) => `${Math.round(x * 100)}%`;
export const score2 = (x) => x.toFixed(2);
