import { useEffect, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { api, errMsg } from '../api.js';
import { useAuth } from '../auth.jsx';
import AuthShell from '../components/AuthShell.jsx';

export default function VerifyEmail() {
  const token = useSearchParams()[0].get('token') || '';
  const { user, setUser } = useAuth();
  const [state, setState] = useState({ status: 'working', msg: '' });
  const started = useRef(false); // StrictMode runs effects twice and the link is single-use

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    api.verifyEmail(token)
      .then(async () => {
        setState({ status: 'ok', msg: '' });
        if (user) setUser(await api.me());
      })
      .catch((e) => setState({ status: 'error', msg: errMsg(e) }));
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <AuthShell title={state.status === 'ok' ? 'Email verified' : state.status === 'error' ? 'Verification failed' : 'Verifying…'}>
      {state.status === 'ok' && <Link to={user ? '/' : '/login'} className="btn btn-primary w-full">{user ? 'Go to dashboard' : 'Sign in'}</Link>}
      {state.status === 'error' && <p role="alert" className="text-sm text-bad">{state.msg}</p>}
    </AuthShell>
  );
}
