import { useEffect, useState } from 'react';
import { NavLink } from 'react-router-dom';
import { useAuth } from '../auth.jsx';

const LINKS = [['/dashboard', 'Dashboard'], ['/skills', 'Skills'], ['/recommendations', 'Recommendations'], ['/settings', 'Settings']];

export default function Navbar() {
  const { user, logout } = useAuth();
  const [theme, setTheme] = useState(() => document.documentElement.dataset.theme || 'dark');

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try { localStorage.setItem('ss-theme', theme); } catch { /* storage may be blocked */ }
  }, [theme]);

  return (
    <header className="sticky top-0 z-30 border-b border-line bg-panel">
      <div className="mx-auto flex h-12 max-w-[1200px] items-center gap-4 px-4 sm:gap-6 sm:px-6">
        <div className="flex shrink-0 items-center gap-2 font-semibold tracking-tight">
          <span className="h-2.5 w-2.5 bg-accent" aria-hidden="true" />
          <span className="hidden sm:inline">Skill Sentinel</span>
        </div>
        <nav className="flex min-w-0 gap-1 overflow-x-auto text-sm">
          {LINKS.map(([to, label]) => (
            <NavLink key={to} to={to} end={to === '/dashboard'}
              className={({ isActive }) => `whitespace-nowrap rounded px-2.5 py-1 ${isActive ? 'bg-raised text-ink' : 'text-dim hover:text-ink'}`}>
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="ml-auto flex shrink-0 items-center gap-2 text-sm">
          <span className="num hidden text-faint md:inline">{user?.username}</span>
          <button className="btn" onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}>
            {theme === 'dark' ? 'Light' : 'Dark'}
          </button>
          <button className="btn" onClick={logout}>Log out</button>
        </div>
      </div>
    </header>
  );
}
