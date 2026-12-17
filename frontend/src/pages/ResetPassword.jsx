import { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { api, errMsg } from '../api.js';
import AuthShell from '../components/AuthShell.jsx';

export default function ResetPassword() {
  const token = useSearchParams()[0].get('token') || '';
  const [pw, setPw] = useState('');
  const [pw2, setPw2] = useState('');
  const [done, setDone] = useState(false);
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    if (pw !== pw2) return setErr("The two passwords don't match");
    setBusy(true); setErr('');
    try { await api.reset(token, pw); setDone(true); } catch (x) { setErr(errMsg(x)); }
    setBusy(false);
  }

  if (!token) {
    return (
      <AuthShell title="Link not valid">
        <p className="text-sm text-dim">This reset link is incomplete. <Link to="/forgot-password" className="text-accent hover:underline">Request a new one</Link>.</p>
      </AuthShell>
    );
  }
  if (done) {
    return (
      <AuthShell title="Password updated" subtitle="Every other device was signed out.">
        <Link to="/login" className="btn btn-primary w-full">Sign in</Link>
      </AuthShell>
    );
  }
  return (
    <AuthShell title="Choose a new password">
      <form onSubmit={submit} className="space-y-3">
        <label className="block text-sm">
          <span className="text-dim">New password</span>
          <input className="input mt-1" type="password" value={pw} onChange={(e) => setPw(e.target.value)} autoComplete="new-password" required minLength={8} />
          <span className="mt-1 block text-xs text-faint">At least 8 characters, with a letter and a number.</span>
        </label>
        <label className="block text-sm">
          <span className="text-dim">Repeat it</span>
          <input className="input mt-1" type="password" value={pw2} onChange={(e) => setPw2(e.target.value)} autoComplete="new-password" required />
        </label>
        {err && <p role="alert" className="text-sm text-bad">{err} {err.includes('expired') && <Link to="/forgot-password" className="underline">Get a new link</Link>}</p>}
        <button className="btn btn-primary w-full" disabled={busy}>Update password</button>
      </form>
    </AuthShell>
  );
}
