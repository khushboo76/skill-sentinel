import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { RISK_COLOR } from '../lib.js';
import ChartTip from './ChartTip.jsx';

export default function SkillChart({ skills }) {
  const data = [...skills].sort((a, b) => b.score - a.score).map((s) => ({ name: s.skill_name, score: s.score, risk: s.risk_category }));
  const tick = { fill: 'var(--dim)', fontSize: 12 };
  return (
    <div style={{ height: Math.max(180, data.length * 28 + 24) }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ left: 0, right: 12, top: 0, bottom: 0 }}>
          <XAxis type="number" domain={[0, 1]} ticks={[0, 0.25, 0.5, 0.75, 1]} tick={tick} axisLine={false} tickLine={false} />
          <YAxis type="category" dataKey="name" width={130} tick={tick} axisLine={false} tickLine={false} />
          <Tooltip cursor={{ fill: 'var(--raised)' }} content={<ChartTip format={(l, p) => `${p.payload.name} · ${p.payload.risk}`} />} />
          <Bar dataKey="score" barSize={10} radius={[0, 2, 2, 0]} isAnimationActive={false}>
            {data.map((d) => <Cell key={d.name} fill={RISK_COLOR[d.risk]} />)}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
