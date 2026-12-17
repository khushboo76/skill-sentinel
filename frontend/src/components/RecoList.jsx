const KIND = { DSA: 'DSA practice', Project: 'Project idea', Learning: 'Revision plan' };

function Linked({ text }) {
  return text.split(/(https?:\/\/\S+)/g).map((part, i) =>
    /^https?:/.test(part) ? (
      <a key={i} href={part} target="_blank" rel="noreferrer" className="text-accent underline underline-offset-2">
        {part.replace(/^https?:\/\/(www\.)?/, '').replace(/\/$/, '')}
      </a>
    ) : part
  );
}

export default function RecoList({ items, onFeedback, compact = false }) {
  return (
    <ul className="divide-y divide-line">
      {items.map((r) => (
        <li key={r.id} className={`py-3 first:pt-0 last:pb-0 ${r.status === 'accepted' ? 'opacity-60' : ''}`}>
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <div className="text-xs text-faint">{KIND[r.type] || r.type} · <span className="text-dim">{r.skill_target}</span></div>
              <div className="mt-0.5 text-sm font-medium">{r.title}</div>
              {!compact && <p className="mt-1.5 whitespace-pre-line text-sm leading-relaxed text-dim"><Linked text={r.content} /></p>}
            </div>
            {r.status === 'pending' ? (
              <div className="flex shrink-0 gap-1.5">
                <button className="btn btn-primary" onClick={() => onFeedback(r.id, true)}>Accept</button>
                <button className="btn" onClick={() => onFeedback(r.id, false)}>Dismiss</button>
              </div>
            ) : (
              <span className="shrink-0 text-xs text-ok">Done</span>
            )}
          </div>
        </li>
      ))}
    </ul>
  );
}
