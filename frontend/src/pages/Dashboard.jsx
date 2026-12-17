import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api, errMsg } from '../api.js';
import EmptyState from '../components/EmptyState.jsx';
import ForecastChart from '../components/ForecastChart.jsx';
import Heatmap from '../components/Heatmap.jsx';
import Panel from '../components/Panel.jsx';
import RecoList from '../components/RecoList.jsx';
import RiskChart from '../components/RiskChart.jsx';
import SkillChart from '../components/SkillChart.jsx';
import SkillTable from '../components/SkillTable.jsx';
import SummaryCards from '../components/SummaryCards.jsx';

export default function Dashboard() {
  const [d, setD] = useState(null);
  const [err, setErr] = useState('');
  const [sel, setSel] = useState(null);
  const [detail, setDetail] = useState(null);
  const navigate = useNavigate();

  const load = useCallback(async () => {
    try {
      const [summary, skills, heat, recos] = await Promise.all([api.summary(), api.skills(), api.heatmap(), api.recos()]);
      setD({ summary, skills, heat, recos });
      setErr('');
    } catch (e) { setErr(errMsg(e)); }
  }, []);
  useEffect(() => { load(); }, [load]);

  // Default the forecast to the skill closest to slipping, ignoring ones already inactive.
  useEffect(() => {
    if (!d?.skills.length || d.skills.some((s) => s.id === sel)) return;
    const live = d.skills.filter((s) => s.risk_category !== 'Inactive');
    const pick = [...(live.length ? live : d.skills)].sort((a, b) => b.decay_probability - a.decay_probability)[0];
    setSel(pick.id);
  }, [d, sel]);
  useEffect(() => { if (sel) api.skill(sel).then(setDetail).catch(() => setDetail(null)); }, [sel]);

  async function feedback(id, accepted) {
    setD((x) => ({ ...x, recos: x.recos.map((r) => (r.id === id ? { ...r, status: accepted ? 'accepted' : 'dismissed' } : r)).filter((r) => r.status !== 'dismissed') }));
    try { await api.feedback(id, accepted); } catch { load(); }
  }

  if (err && !d) return <p role="alert" className="text-bad">{err}</p>;
  if (!d) return (
    <div className="space-y-4" aria-busy="true">
      <div className="panel h-24 animate-pulse" /><div className="panel h-48 animate-pulse" /><div className="panel h-64 animate-pulse" />
    </div>
  );
  if (!d.skills.length) return <EmptyState />;

  const pending = d.recos.filter((r) => r.status === 'pending');
  return (
    <div className="space-y-4">
      {err && <p role="alert" className="text-sm text-bad">{err}</p>}
      <SummaryCards s={d.summary} />

      <Panel title="Activity" right={`last 365 days`}>
        <Heatmap data={d.heat} />
      </Panel>

      <div className="grid gap-4 lg:grid-cols-3">
        <Panel title="Skill scores" className="lg:col-span-2" right="colored by risk"><SkillChart skills={d.skills} /></Panel>
        <Panel title="Risk breakdown"><RiskChart breakdown={d.summary.risk_breakdown} /></Panel>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Panel className="lg:col-span-2" title="Forecast if you stop practicing"
          right={
            <select aria-label="Skill to forecast" value={sel || ''} onChange={(e) => setSel(Number(e.target.value))}
              className="rounded border border-line bg-bg px-2 py-1 text-xs text-ink">
              {d.skills.map((s) => <option key={s.id} value={s.id}>{s.skill_name}</option>)}
            </select>
          }>
          {detail ? (
            <>
              <ForecastChart curve={detail.curve} />
              <p className="mt-2 text-sm text-dim">
                {detail.skill_name} scores <span className="num text-ink">{detail.score.toFixed(2)}</span> now and{' '}
                <span className="num text-ink">{detail.forecast_30.toFixed(2)}</span> in 30 days.{' '}
                {detail.days_until_inactive > 0
                  ? <>It drops below 0.15 in about <span className="num text-ink">{detail.days_until_inactive}</span> days without new activity.</>
                  : 'It is already below the 0.15 inactive line.'}
              </p>
            </>
          ) : <div className="h-[260px] animate-pulse rounded bg-raised" />}
        </Panel>
        <Panel title="Up next" right={<Link to="/recommendations" className="hover:text-ink">View all</Link>}>
          {pending.length
            ? <RecoList items={pending.slice(0, 4)} onFeedback={feedback} compact />
            : <p className="text-sm text-dim">Nothing to practice right now. Every skill is in good shape.</p>}
        </Panel>
      </div>

      <Panel title="Skills" right="select a row to update the forecast" flush>
        <SkillTable skills={d.skills} selectedId={sel} onSelect={(s) => setSel(s.id)} />
      </Panel>
      <div className="text-right text-xs text-faint">
        <button className="hover:text-ink" onClick={() => navigate('/skills')}>Manage skills</button>
      </div>
    </div>
  );
}
