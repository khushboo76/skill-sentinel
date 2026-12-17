import { useCallback, useEffect, useState } from 'react';
import { api, errMsg } from '../api.js';
import Panel from '../components/Panel.jsx';
import RecoList from '../components/RecoList.jsx';

export default function Recommendations() {
  const [items, setItems] = useState(null);
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => api.recos().then(setItems).catch((e) => setErr(errMsg(e))), []);
  useEffect(() => { load(); }, [load]);

  async function feedback(id, accepted) {
    setItems((xs) => xs.map((r) => (r.id === id ? { ...r, status: accepted ? 'accepted' : 'dismissed' } : r)).filter((r) => r.status !== 'dismissed'));
    try { await api.feedback(id, accepted); } catch (e) { setErr(errMsg(e)); load(); }
  }
  async function recompute() {
    setBusy(true);
    try { await api.recompute(); await load(); } catch (e) { setErr(errMsg(e)); }
    setBusy(false);
  }

  const pending = items?.filter((r) => r.status === 'pending') || [];
  const done = items?.filter((r) => r.status === 'accepted') || [];
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Recommendations</h1>
        <button className="btn" onClick={recompute} disabled={busy}>{busy ? 'Recomputing…' : 'Recompute'}</button>
      </div>
      {err && <p role="alert" className="text-sm text-bad">{err}</p>}
      {!items ? <div className="panel h-40 animate-pulse" /> : (
        <>
          <Panel title="To do" right={`${pending.length} open`}>
            {pending.length
              ? <RecoList items={pending} onFeedback={feedback} />
              : <p className="text-sm text-dim">Nothing to practice right now. Recommendations appear when a skill is at risk, decaying or inactive.</p>}
          </Panel>
          {done.length > 0 && <Panel title="Done" right={`${done.length}`}><RecoList items={done} /></Panel>}
          <p className="text-xs text-faint">Dismissed items won't come back.</p>
        </>
      )}
    </div>
  );
}
