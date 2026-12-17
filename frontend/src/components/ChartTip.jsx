// Shared tooltip so every chart looks the same.
export default function ChartTip({ active, payload, label, format }) {
  if (!active || !payload?.length) return null;
  const p = payload[0];
  return (
    <div className="rounded border border-line bg-raised px-2.5 py-1.5 text-xs shadow-none">
      <div className="text-dim">{format ? format(label, p) : p.payload.name ?? label}</div>
      <div className="num">{typeof p.value === 'number' ? p.value.toFixed(2) : p.value}</div>
    </div>
  );
}
