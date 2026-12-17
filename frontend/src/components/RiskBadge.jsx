import { RISK_COLOR } from '../lib.js';

export default function RiskBadge({ risk }) {
  return (
    <span className="inline-flex items-center gap-1.5 whitespace-nowrap text-xs">
      <span className="h-1.5 w-1.5 rounded-full" style={{ background: RISK_COLOR[risk] }} />
      {risk}
    </span>
  );
}
