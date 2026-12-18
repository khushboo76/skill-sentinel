import { Link } from 'react-router-dom';
import AsciiRain from '../components/AsciiRain.jsx';

export default function Landing() {
  return (
    <div className="relative min-h-screen overflow-hidden bg-black text-gray-100">
      <AsciiRain />
      <nav className="relative z-10 flex items-center justify-between p-6">
        <span className="font-mono font-bold">Skill Sentinel</span>
        <Link to="/login" className="rounded border border-gray-400 px-4 py-2 transition hover:bg-gray-100 hover:text-black">
          Sign up
        </Link>
      </nav>
      <main className="relative z-10 mx-auto mt-20 px-6 text-center">
        <h1 className="mx-auto max-w-3xl font-mono text-4xl font-bold leading-tight sm:text-5xl">
          See which skills you&apos;re losing before an interview does.
        </h1>
        <p className="mx-auto mt-5 max-w-2xl text-gray-400">
          Skill Sentinel tracks your GitHub and LeetCode activity, scores every skill, and tells you what to practice next.
        </p>

        <div className="mx-auto mt-12 max-w-4xl rounded-xl border border-gray-700 bg-black/70 p-2 shadow-[0_0_40px_rgba(255,255,255,0.06)]">
          <img
            src="/heatmap.png"
            alt="Skill Sentinel activity heatmap"
            loading="eager"
            className="w-full rounded-lg"
          />
        </div>
      </main>
    </div>
  );
}
