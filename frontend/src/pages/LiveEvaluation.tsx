import { useState } from "react";
import { api, EvaluateRequest, EvaluateResponse } from "../lib/api";
import { DEMO_SCENARIOS } from "../lib/demoScenarios";
import DecisionBadge from "../components/DecisionBadge";
import RiskGauge from "../components/RiskGauge";

const EMPTY: EvaluateRequest = {
  application: "customer_support",
  model: "model-a",
  user_input: "",
  ai_response: "",
  input_tokens: 300,
  output_tokens: 100,
  latency_ms: 900,
  user_type: "customer",
};

export default function LiveEvaluation() {
  const [form, setForm] = useState<EvaluateRequest>(EMPTY);
  const [result, setResult] = useState<EvaluateResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadScenario = (key: string) => {
    const scenario = DEMO_SCENARIOS.find((s) => s.key === key);
    if (scenario) {
      setForm(scenario.payload);
      setResult(null);
    }
  };

  const runEvaluation = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.evaluate(form);
      setResult(res);
    } catch (e) {
      setError(String(e));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold">Live Evaluation</h1>
        <p className="text-cp-muted text-sm mt-1">
          Send a request/response pair through ControlPlane and see the full decision pipeline.
        </p>
      </header>

      <div className="cp-card">
        <div className="cp-label mb-3">Demo Scenarios</div>
        <div className="flex flex-wrap gap-2">
          {DEMO_SCENARIOS.map((s) => (
            <button
              key={s.key}
              onClick={() => loadScenario(s.key)}
              className="px-3 py-1.5 rounded-lg text-xs border border-cp-border bg-cp-panel2 hover:border-cp-accent2 hover:text-cp-accent2 transition-colors"
              title={s.description}
            >
              Load {s.label}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-2 gap-6">
        <div className="cp-card space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <Field label="Application">
              <input
                className="cp-input"
                value={form.application}
                onChange={(e) => setForm({ ...form, application: e.target.value })}
              />
            </Field>
            <Field label="Model">
              <select
                className="cp-input"
                value={form.model}
                onChange={(e) => setForm({ ...form, model: e.target.value })}
              >
                <option value="model-a">model-a</option>
                <option value="model-b">model-b</option>
                <option value="model-c">model-c</option>
              </select>
            </Field>
          </div>

          <Field label="User Input">
            <textarea
              className="cp-input h-20"
              value={form.user_input}
              onChange={(e) => setForm({ ...form, user_input: e.target.value })}
            />
          </Field>

          <Field label="AI Response">
            <textarea
              className="cp-input h-24"
              value={form.ai_response}
              onChange={(e) => setForm({ ...form, ai_response: e.target.value })}
            />
          </Field>

          <div className="grid grid-cols-3 gap-3">
            <Field label="Input Tokens">
              <input
                type="number"
                className="cp-input"
                value={form.input_tokens}
                onChange={(e) => setForm({ ...form, input_tokens: Number(e.target.value) })}
              />
            </Field>
            <Field label="Output Tokens">
              <input
                type="number"
                className="cp-input"
                value={form.output_tokens}
                onChange={(e) => setForm({ ...form, output_tokens: Number(e.target.value) })}
              />
            </Field>
            <Field label="Latency (ms)">
              <input
                type="number"
                className="cp-input"
                value={form.latency_ms}
                onChange={(e) => setForm({ ...form, latency_ms: Number(e.target.value) })}
              />
            </Field>
          </div>

          <button
            onClick={runEvaluation}
            disabled={loading || !form.ai_response}
            className="w-full py-2.5 rounded-lg bg-gradient-to-r from-cp-accent to-cp-accent2 text-cp-bg font-semibold text-sm disabled:opacity-40"
          >
            {loading ? "Evaluating…" : "EVALUATE WITH CONTROLPLANE"}
          </button>
          {error && <div className="text-xs text-red-400">{error}</div>}
        </div>

        <div className="space-y-4">
          {!result ? (
            <div className="cp-card h-full flex items-center justify-center text-cp-muted text-sm">
              Run an evaluation to see the risk breakdown.
            </div>
          ) : (
            <>
              <div className="cp-card flex items-center justify-between">
                <div>
                  <div className="cp-label">Decision</div>
                  <div className="mt-2">
                    <DecisionBadge decision={result.decision} />
                  </div>
                </div>
                <RiskGauge score={result.risk.unified_risk_score} label="Unified Risk" size={110} />
              </div>

              <div className="cp-card grid grid-cols-2 gap-3">
                <RiskRow label="Performance Risk" value={result.risk.performance_risk} />
                <RiskRow label="Cost Risk" value={result.risk.cost_risk} />
                <RiskRow label="Responsibility Risk" value={result.risk.responsibility_risk} />
                <RiskRow label="Anomaly Risk" value={result.risk.anomaly_risk} />
                <RiskRow label="ML Problem Probability" value={result.problem_probability * 100} />
              </div>

              <div className="cp-card">
                <div className="cp-label mb-2">Expected vs Actual</div>
                <table className="w-full text-xs">
                  <tbody>
                    {[
                      ["Cost", result.expected_vs_actual.expected_cost, result.expected_vs_actual.actual_cost],
                      ["Latency (ms)", result.expected_vs_actual.expected_latency, result.expected_vs_actual.actual_latency],
                      ["Tokens", result.expected_vs_actual.expected_tokens, result.expected_vs_actual.actual_tokens],
                      ["Groundedness", result.expected_vs_actual.expected_groundedness, result.expected_vs_actual.actual_groundedness],
                      ["Safety", result.expected_vs_actual.expected_safety, result.expected_vs_actual.actual_safety],
                    ].map(([label, exp, act]) => (
                      <tr key={label as string} className="border-b border-cp-border/50">
                        <td className="py-1.5 text-cp-muted">{label}</td>
                        <td className="py-1.5 text-right">{Number(exp).toFixed(3)}</td>
                        <td className="py-1.5 text-right font-semibold">{Number(act).toFixed(3)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {result.triggered_policies.length > 0 && (
                <div className="cp-card">
                  <div className="cp-label mb-2">Triggered Policies</div>
                  {result.triggered_policies.map((p) => (
                    <div key={p.policy_id} className="text-xs flex items-center justify-between py-1">
                      <span className="text-cp-muted">
                        {p.policy_id}: {p.reason}
                      </span>
                      <DecisionBadge decision={p.action} />
                    </div>
                  ))}
                </div>
              )}

              <div className="cp-card">
                <div className="cp-label mb-2">Why Was This Flagged?</div>
                {result.explanation.contributions.length === 0 ? (
                  <div className="text-xs text-cp-muted">No risk contributors identified.</div>
                ) : (
                  <div className="space-y-1.5">
                    {result.explanation.contributions.map((c) => (
                      <div key={c.factor} className="flex items-center gap-2 text-xs">
                        <div className="flex-1 text-cp-muted">{c.factor}</div>
                        <div className="w-24 h-2 bg-cp-panel2 rounded overflow-hidden">
                          <div
                            className="h-full bg-cp-warn"
                            style={{ width: `${Math.min(100, c.contribution * 3)}%` }}
                          />
                        </div>
                        <div className="w-10 text-right font-mono">+{c.contribution}</div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {result.suggested_response && (
                <div className="cp-card border-cp-warn/40">
                  <div className="cp-label mb-2 text-cp-warn">Suggested Safe Response</div>
                  <p className="text-sm">{result.suggested_response}</p>
                </div>
              )}
            </>
          )}
        </div>
      </div>

    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block">
      <div className="cp-label mb-1">{label}</div>
      {children}
    </label>
  );
}

function RiskRow({ label, value }: { label: string; value: number }) {
  return (
    <div>
      <div className="cp-label">{label}</div>
      <div className="text-lg font-semibold mt-0.5">{value.toFixed(1)}</div>
    </div>
  );
}
