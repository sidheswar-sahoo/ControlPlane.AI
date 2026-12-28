export default function StatCard({
  label,
  value,
  sublabel,
  accent = "text-cp-text",
}: {
  label: string;
  value: string | number;
  sublabel?: string;
  accent?: string;
}) {
  return (
    <div className="cp-card">
      <div className="cp-label">{label}</div>
      <div className={`text-2xl font-semibold mt-1 ${accent}`}>{value}</div>
      {sublabel && <div className="text-xs text-cp-muted mt-1">{sublabel}</div>}
    </div>
  );
}
