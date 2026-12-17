import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import ChartTip from './ChartTip.jsx';

export default function ForecastChart({ curve, height = 220 }) {
  const tick = { fill: 'var(--dim)', fontSize: 12 };
  return (
    <div style={{ height }}>
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={curve} margin={{ left: -12, right: 12, top: 8, bottom: 0 }}>
          <CartesianGrid stroke="var(--line)" vertical={false} />
          <XAxis dataKey="day" type="number" domain={[0, 90]} ticks={[0, 30, 60, 90]} tickFormatter={(d) => (d ? `+${d}d` : 'now')}
            tick={tick} axisLine={{ stroke: 'var(--line)' }} tickLine={false} />
          <YAxis domain={[0, 1]} ticks={[0, 0.25, 0.5, 0.75, 1]} tick={tick} axisLine={false} tickLine={false} />
          <ReferenceLine y={0.15} stroke="var(--dead)" strokeDasharray="4 4"
            label={{ value: 'inactive below 0.15', position: 'insideTopRight', fill: 'var(--dead)', fontSize: 11 }} />
          <Tooltip content={<ChartTip format={(l) => `In ${l} days`} />} />
          <Line type="monotone" dataKey="score" stroke="var(--accent)" strokeWidth={2} dot={false} isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
