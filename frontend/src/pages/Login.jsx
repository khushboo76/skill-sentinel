import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api, errMsg } from '../api.js';
import { useAuth } from '../auth.jsx';
import AuthShell from '../components/AuthShell.jsx';
import GoogleButton from '../components/GoogleButton.jsx';

export default function Login() {
  const { login, signup, google } = useAuth();
  const [mode, setMode] = useState('login');
  const [cfg, setCfg] = useState(null);
  const [f, setF] = useState({ username: '', email: '', password: '' });
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  useEffect(() => { api.config().then(setCfg).catch(() => setCfg({})); }, []);

  async function run(fn) {
    setBusy(true); setErr('');
    try { await fn(); } catch (x) {
      setErr(errMsg(x));
    }
    setBusy(false);
  }
  const submit = (e) => {
    e.preventDefault();
    run(async () => {
      if (mode === 'login') return login(f.username, f.password);
      await signup(f.username, f.email, f.password);
    });
  };

  const login_ = mode === 'login';
  return (
    <AuthShell title={login_ ? 'Sign in' : 'Create your account'} subtitle="See which of your skills are fading before they do.">
      {cfg?.google_client_id && (
        <>
          <GoogleButton clientId={cfg.google_client_id} onCredential={(c) => run(() => google(c))} />
          <div className="my-4 flex items-center gap-3 text-xs text-faint"><span className="h-px flex-1 bg-line" />or<span className="h-px flex-1 bg-line" /></div>
        </>
      )}
      <form onSubmit={submit} className="space-y-3">
        <label className="block text-sm">
          <span className="text-dim">{login_ ? 'Username or email' : 'Username'}</span>
          <input className="input mt-1" value={f.username} onChange={set('username')} autoComplete="username" required minLength={login_ ? 1 : 3} />
        </label>
        {!login_ && (
          <label className="block text-sm">
            <span className="text-dim">Email</span>
            <input className="input mt-1" type="email" value={f.email} onChange={set('email')} autoComplete="email" required />
          </label>
        )}
        <label className="block text-sm">
          <span className="flex justify-between text-dim">
            Password
            {login_ && <Link to="/forgot-password" className="text-accent hover:underline">Forgot password?</Link>}
          </span>
          <input className="input mt-1" type="password" value={f.password} onChange={set('password')}
            autoComplete={login_ ? 'current-password' : 'new-password'} required minLength={login_ ? 1 : 8} />
          {!login_ && <span className="mt-1 block text-xs text-faint">At least 8 characters, with a letter and a number.</span>}
        </label>
        {err && <p role="alert" className="text-sm text-bad">{err}</p>}
        <button className="btn btn-primary w-full" disabled={busy}>{login_ ? 'Sign in' : 'Create account'}</button>
      </form>

      <p className="mt-4 text-sm text-dim">
        {login_ ? 'New here?' : 'Already have an account?'}{' '}
        <button className="text-accent underline underline-offset-2" onClick={() => { setMode(login_ ? 'signup' : 'login'); setErr(''); }}>
          {login_ ? 'Create an account' : 'Sign in'}
        </button>
      </p>
      {login_ && cfg?.google_client_id && <p className="mt-1 text-xs text-faint">Signed up with Google? Use the Google button above.</p>}

    </AuthShell>
  );
}
