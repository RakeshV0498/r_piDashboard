export function fmtGb(n) {
  if (n >= 1000) return `${(n / 1000).toFixed(n % 1000 ? 1 : 0)} TB`;
  return `${Math.round(n * 10) / 10} GB`;
}

export default function StorageBar({ used, total }) {
  if (!total) return <span className="muted">No storage recorded</span>;
  const pct = Math.min(100, (used / total) * 100);
  const level = pct > 90 ? "bad" : pct > 75 ? "warn" : "ok";
  return (
    <div title={`${pct.toFixed(0)}% used`}>
      <div className="bar"><div className={`fill ${level}`} style={{ width: `${pct}%` }} /></div>
      <small className="muted">{fmtGb(used)} / {fmtGb(total)}</small>
    </div>
  );
}
