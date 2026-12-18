import { Link } from 'react-router-dom';
import AsciiRain from '../components/AsciiRain.jsx';

export default function Landing() {
  return (
    <div className="relative min-h-screen overflow-hidden bg-black text-green-400">
      <AsciiRain />
      <nav className="relative z-10 flex items-center justify-between p-6">
        <span className="font-mono font-bold">Skill Sentinel</span>
        <Link to="/login" className="rounded border border-green-400 px-4 py-2 transition hover:bg-green-400 hover:text-black">
          Sign up
        </Link>
      </nav>
      <main className="relative z-10 mx-auto mt-32 max-w-3xl px-6 text-center">
        <h1 className="font-mono text-4xl leading-tight sm:text-5xl">Stop forgetting what you&apos;ve practiced.</h1>
        <p className="mt-4 text-green-200">Track your skills, see them fade, get told what to practice next.</p>
      </main>
    </div>
  );
}
