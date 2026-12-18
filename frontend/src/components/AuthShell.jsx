import { Link } from 'react-router-dom';
import AsciiRain from './AsciiRain.jsx';

export default function AuthShell({ title, subtitle, children }) {
  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden bg-black px-4 py-10 text-gray-100">
      <AsciiRain />
      <div className="relative z-10 w-full max-w-sm rounded-xl border border-gray-800 bg-black/75 p-6 shadow-[0_0_40px_rgba(255,255,255,0.06)]">
        <Link to="/" className="mb-6 flex items-center gap-2 font-semibold">
          <span className="h-2.5 w-2.5 bg-accent" aria-hidden="true" /> Skill Sentinel
        </Link>
        <h1 className="text-xl font-semibold">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-dim">{subtitle}</p>}
        <div className="mt-6">{children}</div>
      </div>
    </div>
  );
}
