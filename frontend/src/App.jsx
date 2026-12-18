import { useState } from 'react';
import { Navigate, Outlet, Route, Routes } from 'react-router-dom';
import { api, errMsg } from './api.js';
import { useAuth } from './auth.jsx';
import Navbar from './components/Navbar.jsx';
import Dashboard from './pages/Dashboard.jsx';
import ForgotPassword from './pages/ForgotPassword.jsx';
import Landing from './pages/Landing.jsx';
import Login from './pages/Login.jsx';
import Recommendations from './pages/Recommendations.jsx';
import ResetPassword from './pages/ResetPassword.jsx';
import Settings from './pages/Settings.jsx';
import Skills from './pages/Skills.jsx';
import VerifyEmail from './pages/VerifyEmail.jsx';

function VerifyBanner({ email }) {
  const [msg, setMsg] = useState('');
  async function resend() {
    try { setMsg((await api.resendVerification(email)).message); } catch (e) { setMsg(errMsg(e)); }
  }
  return (
    <div className="border-b border-line bg-raised px-4 py-2 text-center text-sm text-dim">
      {msg || <>Please verify your email ({email}). <button className="text-accent underline underline-offset-2" onClick={resend}>Resend the link</button></>}
    </div>
  );
}

function ProtectedShell() {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-8 text-dim">Loading…</div>;
  if (!user) return <Navigate to="/login" replace />;
  return (
    <>
      <Navbar />
      {!user.email_verified && <VerifyBanner email={user.email} />}
      <main className="mx-auto max-w-[1200px] px-4 py-6 sm:px-6">
        <Outlet />
      </main>
    </>
  );
}

export default function App() {
  const { user, loading } = useAuth();
  return (
    <Routes>
      <Route path="/" element={loading ? null : user ? <Navigate to="/dashboard" replace /> : <Landing />} />
      <Route path="/login" element={user ? <Navigate to="/dashboard" replace /> : loading ? null : <Login />} />
      <Route path="/forgot-password" element={<ForgotPassword />} />
      <Route path="/reset-password" element={<ResetPassword />} />
      <Route path="/verify-email" element={loading ? null : <VerifyEmail />} />
      <Route element={<ProtectedShell />}>
        <Route path="dashboard" element={<Dashboard />} />
        <Route path="skills" element={<Skills />} />
        <Route path="recommendations" element={<Recommendations />} />
        <Route path="settings" element={<Settings />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
