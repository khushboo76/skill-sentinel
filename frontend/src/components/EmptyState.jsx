import { Link } from 'react-router-dom';

export default function EmptyState() {
  return (
    <div className="panel mx-auto mt-10 max-w-lg p-8">
      <h2 className="text-lg font-semibold">No skills tracked yet</h2>
      <p className="mt-2 text-dim">
        Skills appear once Skill Sentinel sees activity. Connect GitHub or verify your LeetCode account in
        Settings, then sync.
      </p>
      <div className="mt-5 flex gap-2">
        <Link className="btn btn-primary" to="/settings">Open settings</Link>
      </div>
    </div>
  );
}
