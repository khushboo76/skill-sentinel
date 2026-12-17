import { Cell, Pie, PieChart, ResponsiveContainer } from 'recharts';
import { RISKS, RISK_COLOR } from '../lib.js';

export default function RiskChart({ breakdown }) {
  const data = RISKS.map((r) => ({ name: r, value: breakdown[r] || 0 }));
  const total = data.reduce((a, d) => a + d.value, 0);
  return (
    <div className="flex items-center gap-5">
      <div className="h-[140px] w-[140px] shrink-0">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie data={total ? data : [{ name: 'none', value: 1 }]} dataKey="value" innerRadius={46} outerRadius={64}
              paddingAngle={total ? 2 : 0} stroke="none" isAnimationActive={false}>
              {(total ? data : [{ name: 'none' }]).map((d) => <Cell key={d.name} fill={RISK_COLOR[d.name] || 'var(--cell)'} />)}
            </Pie>
          </PieChart>
        </ResponsiveContainer>
      </div>
      <ul className="flex-1 space-y-1.5 text-sm">
        {data.map((d) => (
          <li key={d.name} className="flex items-center gap-2">
            <span className="h-2 w-2 rounded-full" style={{ background: RISK_COLOR[d.name] }} />
            <span className="text-dim">{d.name}</span>
            <span className="num ml-auto">{d.value}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
