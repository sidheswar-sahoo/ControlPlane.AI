function riskColor(score: number): string {
  if (score >= 80) return "#f2545b";
  if (score >= 60) return "#f5a623";
  if (score >= 30) return "#5b8def";
  return "#3ddc97";
}

export default function RiskGauge({ score, label, size = 140 }: { score: number; label?: string; size?: number }) {
  const radius = size / 2 - 10;
  const circumference = 2 * Math.PI * radius;
  const clamped = Math.max(0, Math.min(100, score));
  const offset = circumference - (clamped / 100) * circumference;
  const color = riskColor(clamped);

  return (
    <div className="flex flex-col items-center">
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={radius} stroke="#232c39" strokeWidth={10} fill="none" />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          stroke={color}
          strokeWidth={10}
          fill="none"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          style={{ transition: "stroke-dashoffset 0.6s ease" }}
        />
      </svg>
      <div className="-mt-[92px] flex flex-col items-center" style={{ marginTop: -size / 2 - 30 }}>
        <span className="text-3xl font-bold" style={{ color }}>
          {clamped.toFixed(0)}
        </span>
        <span className="text-[10px] text-cp-muted">/ 100</span>
      </div>
      {label && <span className="cp-label mt-3">{label}</span>}
    </div>
  );
}
