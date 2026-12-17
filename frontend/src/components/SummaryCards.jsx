// One bordered strip with hairline dividers, not four separate cards.
function Cell({ label, value, note, tone }) {
  return (
    <div className="bg-panel p-4">
      <div className="text-xs text-dim">{label}</div>
      <div className="num mt-1 text-2xl" style={tone ? { color: tone } : undefined}>{value}</div>
      <div className="mt-0.5 text-xs text-faint">{note}</div>
    </div>
  );
}

export default function SummaryCards({ s }) {
  return (
    <div className="grid grid-cols-2 gap-px overflow-hidden rounded border border-line bg-line lg:grid-cols-4">
      <Cell label="Skills tracked" value={s.total_skills} note={`${s.total_skills - s.at_risk_count} in good shape`} />
      <Cell label="Needs attention" value={s.at_risk_count} note="at risk, decaying or inactive"
        tone={s.at_risk_count ? 'var(--warn)' : undefined} />
      <Cell label="Current streak" value={`${s.current_streak}d`} note={`longest ${s.longest_streak} days`} />
      <Cell label="Average score" value={s.average_score.toFixed(2)} note="0 to 1, across all skills" />
    </div>
  );
}
