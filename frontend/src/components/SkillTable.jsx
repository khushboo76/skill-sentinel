import { useMemo, useState } from 'react';
import { RISKS, ago, pct, score2 } from '../lib.js';
import RiskBadge from './RiskBadge.jsx';

const COLS = [
  { key: 'skill_name', label: 'Skill' },
  { key: 'category', label: 'Type', hide: true },
  { key: 'score', label: 'Score', num: true },
  { key: 'decay_probability', label: 'Decay', num: true },
  { key: 'risk_category', label: 'Risk' },
  { key: 'last_activity_at', label: 'Last active' },
  { key: 'activity_count', label: 'Activity', num: true, hide: true },
];
const sortValue = (s, key) => (key === 'risk_category' ? RISKS.indexOf(s[key]) : key === 'last_activity_at' ? s[key] || '' : s[key]);

export default function SkillTable({ skills, onSelect, selectedId }) {
  const [sort, setSort] = useState({ key: 'decay_probability', dir: -1 });
  const rows = useMemo(() => [...skills].sort((a, b) => {
    const x = sortValue(a, sort.key), y = sortValue(b, sort.key);
    return (x < y ? -1 : x > y ? 1 : 0) * sort.dir;
  }), [skills, sort]);

  const toggle = (key) => setSort((s) => (s.key === key ? { key, dir: -s.dir } : { key, dir: key === 'skill_name' || key === 'category' ? 1 : -1 }));

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-line text-left text-xs text-dim">
            {COLS.map((c) => (
              <th key={c.key} className={`px-4 py-2 font-normal ${c.num ? 'text-right' : ''} ${c.hide ? 'hidden md:table-cell' : ''}`}
                aria-sort={sort.key === c.key ? (sort.dir > 0 ? 'ascending' : 'descending') : 'none'}>
                <button onClick={() => toggle(c.key)} className="hover:text-ink">
                  {c.label}{sort.key === c.key ? (sort.dir > 0 ? ' ↑' : ' ↓') : ''}
                </button>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((s) => (
            <tr key={s.id} tabIndex={0} onClick={() => onSelect(s)} onKeyDown={(e) => e.key === 'Enter' && onSelect(s)}
              className={`cursor-pointer border-b border-line last:border-0 hover:bg-raised ${selectedId === s.id ? 'bg-raised' : ''}`}>
              <td className="px-4 py-2.5 font-medium">{s.skill_name}</td>
              <td className="hidden px-4 py-2.5 text-dim md:table-cell">{s.category}</td>
              <td className="px-4 py-2.5 text-right">
                <span className="num">{score2(s.score)}</span>
                <div className="ml-auto mt-1 h-[3px] w-16 bg-line"><div className="h-full bg-accent" style={{ width: pct(s.score) }} /></div>
              </td>
              <td className="num px-4 py-2.5 text-right">{pct(s.decay_probability)}</td>
              <td className="px-4 py-2.5"><RiskBadge risk={s.risk_category} /></td>
              <td className="whitespace-nowrap px-4 py-2.5 text-dim">{ago(s.last_activity_at)}</td>
              <td className="num hidden px-4 py-2.5 text-right text-dim md:table-cell">{s.activity_count}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
