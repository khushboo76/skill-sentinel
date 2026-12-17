import { useState } from 'react';
import { Link } from 'react-router-dom';
import { api, errMsg } from '../api.js';
import AuthShell from '../components/AuthShell.jsx';

export default function ForgotPassword() {
  const [email, setEmail] = useState('');
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setBusy(true); setErr('');
    try { setMsg((await api.forgot(email)).message); } catch (x) { setErr(errMsg(x)); }
    setBusy(false);
  }

  return (
    <AuthShell title="Reset your password" subtitle="Enter your account email and we'll send you a link.">
      {msg ? (
        <>
          <p className="text-sm text-ok">{msg}</p>
          <p className="mt-2 text-sm text-dim">The link works for one hour. Check your spam folder if it doesn't arrive.</p>
        </>
      ) : (
        <form onSubmit={submit} className="space-y-3">
          <label className="block text-sm">
            <span className="text-dim">Email</span>
            <input className="input mt-1" type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" required />
          </label>
          {err && <p role="alert" className="text-sm text-bad">{err}</p>}
          <button className="btn btn-primary w-full" disabled={busy}>Send reset link</button>
        </form>
      )}
      <p className="mt-4 text-sm"><Link to="/login" className="text-accent hover:underline">Back to sign in</Link></p>
    </AuthShell>
  );
}
