import { useMemo } from 'react';

const CELL = 11, GAP = 3, STEP = CELL + GAP, LEFT = 28, TOP = 16, DAY = 86400000;
const OPACITY = [0, 0.28, 0.5, 0.75, 1];
const level = (n) => (n === 0 ? 0 : n === 1 ? 1 : n <= 3 ? 2 : n <= 6 ? 3 : 4);
const iso = (ms) => new Date(ms).toISOString().slice(0, 10);

export default function Heatmap({ data }) {
  const { cells, months, total } = useMemo(() => {
    const counts = new Map(data.map((d) => [d.date, d.count]));
    const now = new Date();
    const today = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate());
    const dow = new Date(today).getUTCDay();
    const span = 52 * 7 + dow;
    const start = today - span * DAY;
    const cells = [], months = [];
    let total = 0, lastMonth = -1;
    for (let i = 0; i <= span; i++) {
      const ms = start + i * DAY;
      const col = Math.floor(i / 7), row = i % 7, key = iso(ms), n = counts.get(key) || 0;
      total += n;
      cells.push({ key, col, row, n });
      if (row === 0) {
        const m = new Date(ms).getUTCMonth();
        if (m !== lastMonth) {
          lastMonth = m;
          if (!months.length || col - months[months.length - 1].col >= 3)
            months.push({ col, label: new Date(ms).toLocaleString('en', { month: 'short', timeZone: 'UTC' }) });
        }
      }
    }
    return { cells, months, total };
  }, [data]);

  const width = LEFT + 53 * STEP;
  return (
    <div>
      <div className="overflow-x-auto">
        <svg width={width} height={TOP + 7 * STEP} role="img" aria-label={`${total} activities in the last year`}>
          {months.map((m) => (
            <text key={m.col} x={LEFT + m.col * STEP} y={10} fontSize="10" fill="var(--faint)">{m.label}</text>
          ))}
          {[1, 3, 5].map((r) => (
            <text key={r} x={0} y={TOP + r * STEP + 9} fontSize="10" fill="var(--faint)">{['Mon', 'Wed', 'Fri'][(r - 1) / 2]}</text>
          ))}
          {cells.map((c) => (
            <rect key={c.key} x={LEFT + c.col * STEP} y={TOP + c.row * STEP} width={CELL} height={CELL} rx="2"
              fill={c.n ? 'var(--accent)' : 'var(--cell)'} fillOpacity={c.n ? OPACITY[level(c.n)] : 1}>
              <title>{`${c.n} ${c.n === 1 ? 'activity' : 'activities'} on ${c.key}`}</title>
            </rect>
          ))}
        </svg>
      </div>
      <div className="mt-2 flex items-center justify-end gap-1.5 text-xs text-faint">
        Less
        {OPACITY.map((o, i) => (
          <span key={i} className="inline-block h-[11px] w-[11px] rounded-sm"
            style={{ background: i ? 'var(--accent)' : 'var(--cell)', opacity: i ? o : 1 }} />
        ))}
        More
      </div>
    </div>
  );
}
