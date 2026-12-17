import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { api, errMsg } from '../api.js';
import { useAuth } from '../auth.jsx';
import Panel from '../components/Panel.jsx';
import { fmtDateTime } from '../lib.js';

function Row({ name, children, action }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line py-3 first:pt-0 last:border-0 last:pb-0">
      <div className="min-w-0">
        <div className="text-sm font-medium">{name}</div>
        <div className="mt-0.5 text-sm text-dim">{children}</div>
      </div>
      {action}
    </div>
  );
}

function LeetcodeLink({ user, setUser, fail, ok }) {
  const [name, setName] = useState('');
  const [busy, setBusy] = useState(false);
  const pending = user.leetcode_pending;
  const call = async (fn, done) => {
    setBusy(true);
    try { setUser(await fn()); if (done) ok(done); } catch (x) { fail(errMsg(x)); }
    setBusy(false);
  };

  if (user.leetcode_verified) {
    return (
      <Row name="LeetCode" action={<button className="btn" disabled={busy} onClick={() => call(api.leetcodeDisconnect, 'LeetCode disconnected.')}>Disconnect</button>}>
        Verified as <span className="num text-ink">{user.leetcode_username}</span>
      </Row>
    );
  }
  if (pending) {
    return (
      <Row name="LeetCode" action={null}>
        <p>Prove <span className="num text-ink">{pending.username}</span> is yours:</p>
        <ol className="mt-2 list-decimal space-y-1 pl-5">
          <li>On LeetCode, open <b>Edit Profile</b> and paste this code into your <b>Summary</b>, then save.</li>
          <li>Come back here and press Verify. You can remove the code afterwards.</li>
        </ol>
        <div className="mt-3 flex items-center gap-2">
          <code className="num rounded border border-line bg-bg px-3 py-1.5 text-ink">{pending.code}</code>
          <button className="btn" onClick={() => navigator.clipboard?.writeText(pending.code)}>Copy</button>
        </div>
        <div className="mt-3 flex gap-2">
          <button className="btn btn-primary" disabled={busy} onClick={() => call(api.leetcodeVerify, 'LeetCode account verified.')}>Verify</button>
          <button className="btn" disabled={busy} onClick={() => call(api.leetcodeDisconnect)}>Cancel</button>
        </div>
        <p className="mt-2 text-xs text-faint">The code expires 30 minutes after it was created.</p>
      </Row>
    );
  }
  return (
    <Row name="LeetCode">
      <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); call(() => api.leetcodeStart(name.trim())); }}>
        <input className="input !w-48" placeholder="your LeetCode username" value={name} onChange={(e) => setName(e.target.value)} required maxLength={50} aria-label="LeetCode username" />
        <button className="btn" disabled={busy}>Get code</button>
      </form>
      <p className="mt-1 text-xs text-faint">You'll put a one-time code in your LeetCode profile to prove the account is yours.</p>
    </Row>
  );
}

export default function Settings() {
  const { user, setUser } = useAuth();
  const [cfg, setCfg] = useState(null);
  const [sync, setSync] = useState({ status: user.sync_status, last_sync_at: user.last_sync_at, error: user.sync_error });
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);
  const [pw, setPw] = useState({ current: '', next: '' });
  const [params, setParams] = useSearchParams();
  const running = sync.status === 'running';
  const ok = (m) => { setMsg(m); setErr(''); };
  const fail = (m) => { setErr(m); setMsg(''); };

  useEffect(() => { api.config().then(setCfg).catch(() => setCfg({})); }, []);

  // Back from GitHub's consent screen.
  useEffect(() => {
    const gh = params.get('github');
    if (!gh) return;
    if (gh === 'connected') { ok('GitHub connected.'); api.me().then(setUser); } else fail(params.get('reason') || 'GitHub connection failed.');
    setParams({}, { replace: true });
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  // Poll while a background sync is running, then refresh the profile for new stats.
  useEffect(() => {
    if (!running) return;
    const t = setInterval(async () => {
      try {
        const s = await api.syncStatus();
        setSync(s);
        if (s.status !== 'running') setUser(await api.me());
      } catch { /* keep polling */ }
    }, 1800);
    return () => clearInterval(t);
  }, [running, setUser]);

  async function run(fn, done) {
    setBusy(true); setErr(''); setMsg('');
    try { await fn(); if (done) ok(done); } catch (x) { fail(errMsg(x)); }
    setBusy(false);
  }
  const connectGithub = () => run(async () => { window.location.href = (await api.githubAuthorize()).url; });
  const start = (which) => run(async () => setSync(await api.sync(which)));
  async function changePassword(e) {
    e.preventDefault();
    await run(async () => {
      await api.changePassword(pw.current || null, pw.next);
      setPw({ current: '', next: '' });
      setUser(await api.me());
    }, 'Password changed. Other devices were signed out.');
  }

  const stats = user.leetcode_stats;
  const linked = user.github_connected || user.leetcode_verified;
  return (
    <div className="max-w-2xl space-y-4">
      <h1 className="text-xl font-semibold">Settings</h1>
      {err && <p role="alert" className="text-sm text-bad">{err}</p>}
      {msg && <p className="text-sm text-ok">{msg}</p>}

      <Panel title="Connected accounts" right="only accounts you can prove are yours">
        <Row name="GitHub"
          action={user.github_connected
            ? <button className="btn" disabled={busy} onClick={() => run(async () => setUser(await api.githubDisconnect()), 'GitHub disconnected.')}>Disconnect</button>
            : cfg?.github_enabled ? <button className="btn btn-primary" disabled={busy} onClick={connectGithub}>Connect GitHub</button> : null}>
          {user.github_connected
            ? <>Connected as <span className="num text-ink">{user.github_username}</span></>
            : cfg?.github_enabled ? 'Sign in with GitHub so we only read your own public activity.'
              : "Not set up on this server yet (the admin needs to add GitHub OAuth keys)."}
        </Row>
        <LeetcodeLink user={user} setUser={setUser} ok={ok} fail={fail} />
      </Panel>

      <Panel title="Sync" right={running ? 'running…' : sync.status}>
        <div className="flex flex-wrap gap-2">
          <button className="btn" disabled={running || !user.github_connected} onClick={() => start('github')}>Sync GitHub</button>
          <button className="btn" disabled={running || !user.leetcode_verified} onClick={() => start('leetcode')}>Sync LeetCode</button>
          <button className="btn btn-primary" disabled={running || !linked} onClick={() => start('all')}>Sync both</button>
        </div>
        {!linked && <p className="mt-3 text-sm text-dim">Connect GitHub or verify LeetCode above to sync your activity.</p>}
        <p className="mt-3 text-sm text-dim">Last synced: <span className="num text-ink">{fmtDateTime(sync.last_sync_at)}</span></p>
        {sync.error && (sync.status === 'failed'
          ? <p role="alert" className="mt-2 text-sm text-bad">{sync.error} Anything that failed keeps its previous data.</p>
          : <p className="mt-2 text-sm text-warn">{sync.error}</p>)}
        {stats && (
          <p className="mt-2 text-sm text-dim">
            LeetCode solved: <span className="num text-ink">{stats.all}</span> (
            <span className="num">{stats.easy}</span> easy, <span className="num">{stats.medium}</span> medium, <span className="num">{stats.hard}</span> hard)
          </p>
        )}
      </Panel>

      <Panel title="Account">
        <Row name="Email" action={!user.email_verified ? <button className="btn" disabled={busy} onClick={() => run(async () => ok((await api.resendVerification(user.email)).message))}>Resend link</button> : null}>
          <span className="text-ink">{user.email}</span> · {user.email_verified ? <span className="text-ok">verified</span> : <span className="text-warn">not verified</span>}
        </Row>
        <Row name="Google">{user.google_linked ? 'Linked: you can sign in with Google.' : 'Not linked. Signing in with Google using this email links it automatically.'}</Row>
        <div className="pt-3">
          <div className="text-sm font-medium">{user.has_password ? 'Change password' : 'Add a password'}</div>
          {!user.has_password && <p className="mt-0.5 text-sm text-dim">You signed up with Google. Add a password to also sign in with your email.</p>}
          <form onSubmit={changePassword} className="mt-2 grid gap-2 sm:grid-cols-2">
            {user.has_password && <input className="input" type="password" placeholder="Current password" autoComplete="current-password" value={pw.current} onChange={(e) => setPw({ ...pw, current: e.target.value })} required />}
            <input className="input" type="password" placeholder="New password (8+ characters, letter and number)" autoComplete="new-password" value={pw.next} onChange={(e) => setPw({ ...pw, next: e.target.value })} required minLength={8} />
            <div className="sm:col-span-2"><button className="btn" disabled={busy}>{user.has_password ? 'Change password' : 'Set password'}</button></div>
          </form>
        </div>
      </Panel>

      <Panel title="Data">
        <p className="text-sm text-dim">Scores and recommendations update after every sync. Recompute them from your current activity at any time.</p>
        <div className="mt-3 flex flex-wrap gap-2">
          <button className="btn" disabled={busy} onClick={() => run(api.recompute, 'Scores and recommendations recomputed.')}>Recompute scores</button>
        </div>
      </Panel>
    </div>
  );
}
