import { useState } from "react";
import { api } from "../lib/api";

export default function Drift() {
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const check = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.drift();
      setResult(res);
    } catch (e) {
      setError(String(e));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Drift Monitoring</h1>
          <p className="text-cp-muted text-sm mt-1">
            Compares historical vs recent distributions using Population Stability Index (PSI).
          </p>
        </div>
        <button
          onClick={check}
          disabled={loading}
          className="px-4 py-2 rounded-lg text-sm bg-gradient-to-r from-cp-accent to-cp-accent2 text-cp-bg font-semibold"
        >
          {loading ? "Checking…" : "Run Drift Check"}
        </button>
      </header>

      {error && <div className="cp-card text-red-400 text-sm">{error}</div>}

      {!result ? (
        <div className="cp-card text-cp-muted text-sm">
          Click "Run Drift Check" to compare current AI behavior against the historical baseline. If fewer than 30
          live evaluations have been run yet, this uses a built-in simulated drift window for demo purposes
          (clearly labeled below).
        </div>
      ) : (
        <>
          <div
            className={`cp-card border-2 ${
              result.drift_detected ? "border-cp-danger/50" : "border-cp-accent/50"
            }`}
          >
            <div className="flex items-center justify-between">
              <div>
                <div className="cp-label">Status</div>
                <div className={`text-xl font-bold mt-1 ${result.drift_detected ? "text-cp-danger" : "text-cp-accent"}`}>
                  {result.drift_detected ? "AI BEHAVIOR DRIFT DETECTED" : "No Significant Drift"}
                </div>
              </div>
              <div className="text-right">
                <div className="cp-label">Drift Score (PSI)</div>
                <div className="text-2xl font-bold mt-1">{result.drift_score}</div>
              </div>
            </div>
            <p className="text-sm mt-3 text-cp-text">{result.recommendation}</p>
            <p className="text-xs text-cp-muted mt-2">
              Method: {result.method} · Source: {result.source}
            </p>
          </div>

          <div className="cp-card">
            <div className="cp-label mb-3">Per-Feature PSI</div>
            <div className="space-y-2">
              {Object.entries(result.feature_psi).map(([feature, psi]) => (
                <div key={feature}>
                  <div className="flex justify-between text-xs mb-1">
                    <span className="text-cp-muted">{feature}</span>
                    <span className={result.affected_features.includes(feature) ? "text-cp-warn font-semibold" : ""}>
                      {(psi as number).toFixed(4)}
                    </span>
                  </div>
                  <div className="h-2 bg-cp-panel2 rounded overflow-hidden">
                    <div
                      className={`h-full ${result.affected_features.includes(feature) ? "bg-cp-warn" : "bg-cp-accent2"}`}
                      style={{ width: `${Math.min(100, (psi as number) * 200)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          {result.affected_features.length > 0 && (
            <div className="cp-card">
              <div className="cp-label mb-2">Affected Features</div>
              <div className="flex gap-2 flex-wrap">
                {result.affected_features.map((f: string) => (
                  <span key={f} className="px-2 py-1 rounded bg-cp-warn/15 text-cp-warn text-xs">
                    {f}
                  </span>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
