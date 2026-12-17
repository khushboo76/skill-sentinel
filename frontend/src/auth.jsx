import { createContext, useContext, useEffect, useState } from 'react';
import { api } from './api.js';

const Ctx = createContext(null);
export const useAuth = () => useContext(Ctx);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.me().then(setUser).catch(() => setUser(null)).finally(() => setLoading(false));
    const onLogout = () => setUser(null);
    window.addEventListener('ss-logout', onLogout);
    return () => window.removeEventListener('ss-logout', onLogout);
  }, []);

  const value = {
    user, setUser, loading,
    login: async (u, p) => { const r = await api.login(u, p); setUser(r.user); },
    // Resolves with the response so the page can tell "check your email" from "you're in".
    signup: async (u, e, p) => { const r = await api.signup(u, e, p); if (r.user) setUser(r.user); return r; },
    google: async (credential) => { const r = await api.google(credential); setUser(r.user); },
    logout: async () => { try { await api.logout(); } catch { /* the cookie expires anyway */ } setUser(null); },
  };
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}
