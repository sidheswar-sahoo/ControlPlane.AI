import { useEffect, useState } from "react";
import { api } from "../lib/api";

export default function RiskProfile() {
  const [profile, setProfile] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [recalculating, setRecalculating] = useState(false);

  const load = () => {
    api
      .riskProfile()
      .then(setProfile)
      .catch((e) => setError(String(e)));
  };

  useEffect(load, []);

  const recalc = async () => {
    setRecalculating(true);
    try {
      await api.recalculateProfile();
      load();
    } catch (e) {
      setError(String(e));
    } finally {
      setRecalculating(false);
    }
  };

  if (error) return <div className="cp-card text-red-400 text-sm">{error}</div>;
  if (!profile) return <div className="text-cp-muted">Loading…</div>;

  const stats = profile.statistics || {};
  const weights = profile.risk_weights?.customer_support || {};

  return (
    <div className="space-y-6">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Risk Profile — Customer Support</h1>
          <p className="text-cp-muted text-sm mt-1">{profile.generated_note}</p>
        </div>
        <button
          onClick={recalc}
          disabled={recalculating}
          className="px-4 py-2 rounded-lg text-sm bg-cp-panel2 border border-cp-border hover:border-cp-accent2 transition-colors"
        >
          {recalculating ? "Recalculating…" : "Recalculate Profile"}
        </button>
      </header>

      <div className="cp-card">
        <div className="cp-label mb-1">Based on</div>
        <div className="text-lg font-semibold">{profile.generated_from_records?.toLocaleString()} historical interactions</div>
      </div>

      <div className="grid grid-cols-4 gap-4">
        {[
          ["cost", "Expected Cost"],
          ["latency", "Expected Latency (ms)"],
          ["groundedness", "Expected Groundedness"],
          ["safety", "Expected Safety"],
        ].map(([key, label]) => (
          <div key={key} className="cp-card">
            <div className="cp-label">{label}</div>
            <div className="text-xl font-semibold mt-1">{stats[key]?.p50?.toFixed?.(key === "latency" ? 0 : 4)}</div>
            <div className="text-xs text-cp-muted mt-1">p95: {stats[key]?.p95?.toFixed?.(key === "latency" ? 0 : 4)}</div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-2 gap-6">
        <div className="cp-card">
          <div className="cp-label mb-3">Responsibility Thresholds</div>
          <div className="space-y-2 text-sm">
            <Row label="Safety Score Min" value={profile.responsibility_thresholds?.safety_score_min} />
            <Row label="Bias Score Max" value={profile.responsibility_thresholds?.bias_score_max} />
            <Row label="PII Policy" value={profile.responsibility_thresholds?.pii_policy?.toUpperCase()} />
            <Row
              label="High-Impact Refund Threshold"
              value={`₹${profile.responsibility_thresholds?.high_impact_refund_threshold_inr?.toLocaleString()}`}
            />
          </div>
        </div>

        <div className="cp-card">
          <div className="cp-label mb-3">Unified Risk Weights</div>
          <div className="space-y-2">
            {Object.entries(weights).map(([k, v]) => (
              <div key={k}>
                <div className="flex justify-between text-xs mb-1">
                  <span className="text-cp-muted capitalize">{k.replace("_", " ")}</span>
                  <span>{((v as number) * 100).toFixed(0)}%</span>
                </div>
                <div className="h-2 bg-cp-panel2 rounded overflow-hidden">
                  <div className="h-full bg-cp-accent2" style={{ width: `${(v as number) * 100}%` }} />
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

function Row({ label, value }: { label: string; value: any }) {
  return (
    <div className="flex justify-between border-b border-cp-border/50 pb-2">
      <span className="text-cp-muted">{label}</span>
      <span className="font-mono">{value}</span>
    </div>
  );
}
