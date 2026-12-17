import { Link } from 'react-router-dom';

export default function AuthShell({ title, subtitle, children }) {
  return (
    <div className="flex min-h-screen items-center justify-center px-4 py-10">
      <div className="w-full max-w-sm">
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
