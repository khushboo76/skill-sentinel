import { useCallback, useEffect, useState } from 'react';
import { api, errMsg } from '../api.js';
import ForecastChart from '../components/ForecastChart.jsx';
import Panel from '../components/Panel.jsx';
import RiskBadge from '../components/RiskBadge.jsx';
import SkillTable from '../components/SkillTable.jsx';
import { ago, fmtDate, pct } from '../lib.js';

function Stat({ label, value }) {
  return (
    <div>
      <div className="text-xs text-dim">{label}</div>
      <div className="num mt-0.5 text-base">{value}</div>
    </div>
  );
}

function Drawer({ id, onClose, onDeleted }) {
  const [s, setS] = useState(null);
  const [confirm, setConfirm] = useState(false);
  const [err, setErr] = useState('');

  useEffect(() => { api.skill(id).then(setS).catch((e) => setErr(errMsg(e))); }, [id]);
  useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && onClose();
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);

  async function remove() {
    try { await api.deleteSkill(id); onDeleted(); } catch (e) { setErr(errMsg(e)); }
  }

  return (
    <>
      <div className="fixed inset-0 z-40 bg-black/50" onClick={onClose} />
      <aside role="dialog" aria-label="Skill details" className="fixed right-0 top-0 z-50 flex h-full w-full animate-slide flex-col overflow-y-auto border-l border-line bg-panel sm:w-[440px]">
        <div className="flex items-start justify-between border-b border-line px-5 py-4">
          <div>
            <h2 className="text-lg font-semibold">{s?.skill_name || 'Skill'}</h2>
            {s && <div className="mt-1 flex items-center gap-3"><RiskBadge risk={s.risk_category} /><span className="text-xs text-dim">{s.category}</span></div>}
          </div>
          <button className="btn" onClick={onClose}>Close</button>
        </div>
        {err && <p role="alert" className="px-5 pt-4 text-sm text-bad">{err}</p>}
        {s && (
          <div className="space-y-6 p-5">
            <div className="grid grid-cols-2 gap-4">
              <Stat label="Score" value={s.score.toFixed(2)} />
              <Stat label="Decay probability" value={pct(s.decay_probability)} />
              <Stat label="Half-life" value={`${s.half_life_days} days`} />
              <Stat label="Activities" value={s.activity_count} />
              <Stat label="Last active" value={s.last_activity_at ? `${fmtDate(s.last_activity_at)} (${ago(s.last_activity_at)})` : 'never'} />
              <Stat label="Falls below 0.15" value={s.days_until_inactive ? `in ~${s.days_until_inactive} days` : 'already'} />
            </div>
            <div>
              <h3 className="mb-2 text-sm font-medium">Score forecast with no new activity</h3>
              <ForecastChart curve={s.curve} height={200} />
              <div className="mt-2 grid grid-cols-3 gap-2 text-center">
                {[['30 days', s.forecast_30], ['60 days', s.forecast_60], ['90 days', s.forecast_90]].map(([l, v]) => (
                  <div key={l} className="rounded border border-line py-2">
                    <div className="text-xs text-dim">{l}</div><div className="num">{v.toFixed(2)}</div>
                  </div>
                ))}
              </div>
            </div>
            <div className="border-t border-line pt-4">
              {confirm ? (
                <div className="flex items-center gap-2 text-sm">
                  <span className="text-dim">Delete this skill and its activity history?</span>
                  <button className="btn" style={{ color: 'var(--bad)' }} onClick={remove}>Delete</button>
                  <button className="btn" onClick={() => setConfirm(false)}>Cancel</button>
                </div>
              ) : <button className="btn" onClick={() => setConfirm(true)}>Delete skill</button>}
            </div>
          </div>
        )}
      </aside>
    </>
  );
}

export default function Skills() {
  const [skills, setSkills] = useState(null);
  const [open, setOpen] = useState(null);
  const [err, setErr] = useState('');
  const [name, setName] = useState('');
  const [category, setCategory] = useState('language');

  const load = useCallback(() => api.skills().then(setSkills).catch((e) => setErr(errMsg(e))), []);
  useEffect(() => { load(); }, [load]);

  async function add(e) {
    e.preventDefault();
    setErr('');
    try { await api.addSkill(name.trim(), category); setName(''); load(); } catch (x) { setErr(errMsg(x)); }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <h1 className="text-xl font-semibold">Skills</h1>
        <form onSubmit={add} className="flex flex-wrap gap-2">
          <input className="input !w-48" placeholder="Add a skill, e.g. Rust" value={name} onChange={(e) => setName(e.target.value)} required maxLength={100} aria-label="Skill name" />
          <select className="input !w-32" value={category} onChange={(e) => setCategory(e.target.value)} aria-label="Category">
            <option value="language">Language</option><option value="dsa">DSA topic</option><option value="other">Other</option>
          </select>
          <button className="btn btn-primary">Add skill</button>
        </form>
      </div>
      {err && <p role="alert" className="text-sm text-bad">{err}</p>}
      <Panel flush>
        {!skills ? <div className="h-40 animate-pulse bg-raised" />
          : skills.length ? <SkillTable skills={skills} onSelect={(s) => setOpen(s.id)} selectedId={open} />
          : <p className="p-6 text-dim">No skills yet. Add one above or sync from Settings.</p>}
      </Panel>
      <p className="text-xs text-faint">A skill shows as inactive until dated activity for it appears. That includes LeetCode topics that only appear in your all-time totals: LeetCode gives dates for just your most recent submissions.</p>
      {open && <Drawer id={open} onClose={() => setOpen(null)} onDeleted={() => { setOpen(null); load(); }} />}
    </div>
  );
}
