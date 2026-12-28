import { useEffect, useState } from "react";
import { api } from "../lib/api";
import DecisionBadge from "../components/DecisionBadge";

const EMPTY_POLICY = {
  name: "",
  condition: "",
  condition_type: "risk_threshold",
  threshold: 50,
  action: "MONITOR",
  severity: "medium",
  enabled: true,
};

export default function Policies() {
  const [policies, setPolicies] = useState<any[] | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState<any>(EMPTY_POLICY);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    api
      .policies()
      .then(setPolicies)
      .catch((e) => setError(String(e)));
  };

  useEffect(load, []);

  const submit = async () => {
    try {
      await api.addPolicy(form);
      setShowForm(false);
      setForm(EMPTY_POLICY);
      load();
    } catch (e) {
      setError(String(e));
    }
  };

  return (
    <div className="space-y-6">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Policy Engine</h1>
          <p className="text-cp-muted text-sm mt-1">
            Deterministic rules that can override ML predictions when they fire.
          </p>
        </div>
        <button
          onClick={() => setShowForm(!showForm)}
          className="px-4 py-2 rounded-lg text-sm bg-gradient-to-r from-cp-accent to-cp-accent2 text-cp-bg font-semibold"
        >
          {showForm ? "Cancel" : "+ Add Policy"}
        </button>
      </header>

      {error && <div className="text-red-400 text-sm">{error}</div>}

      {showForm && (
        <div className="cp-card space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <input
              className="cp-input"
              placeholder="Policy name"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
            />
            <select
              className="cp-input"
              value={form.condition_type}
              onChange={(e) => setForm({ ...form, condition_type: e.target.value })}
            >
              {["pii_detected", "risk_threshold", "high_impact_amount", "policy_violation", "high_impact_action", "anomaly_flag"].map(
                (c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                )
              )}
            </select>
          </div>
          <input
            className="cp-input"
            placeholder="Condition description"
            value={form.condition}
            onChange={(e) => setForm({ ...form, condition: e.target.value })}
          />
          <div className="grid grid-cols-3 gap-3">
            <input
              type="number"
              className="cp-input"
              placeholder="Threshold (optional)"
              value={form.threshold}
              onChange={(e) => setForm({ ...form, threshold: Number(e.target.value) })}
            />
            <select className="cp-input" value={form.action} onChange={(e) => setForm({ ...form, action: e.target.value })}>
              {["ALLOW", "MONITOR", "MODIFY", "BLOCK", "HUMAN_REVIEW"].map((a) => (
                <option key={a} value={a}>
                  {a}
                </option>
              ))}
            </select>
            <select className="cp-input" value={form.severity} onChange={(e) => setForm({ ...form, severity: e.target.value })}>
              {["low", "medium", "high", "critical"].map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>
          <button onClick={submit} className="px-4 py-2 rounded-lg text-sm bg-cp-accent text-cp-bg font-semibold">
            Save Policy
          </button>
        </div>
      )}

      <div className="cp-card">
        {!policies ? (
          <div className="text-cp-muted text-sm">Loading…</div>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-cp-muted border-b border-cp-border">
                <th className="pb-2 font-normal">ID</th>
                <th className="pb-2 font-normal">Name</th>
                <th className="pb-2 font-normal">Condition</th>
                <th className="pb-2 font-normal">Action</th>
                <th className="pb-2 font-normal">Severity</th>
                <th className="pb-2 font-normal">Enabled</th>
              </tr>
            </thead>
            <tbody>
              {policies.map((p) => (
                <tr key={p.policy_id} className="border-b border-cp-border/50">
                  <td className="py-2 font-mono text-xs text-cp-muted">{p.policy_id}</td>
                  <td className="py-2">{p.name}</td>
                  <td className="py-2 text-cp-muted text-xs">{p.condition}</td>
                  <td className="py-2">
                    <DecisionBadge decision={p.action} />
                  </td>
                  <td className="py-2 capitalize">{p.severity}</td>
                  <td className="py-2">{p.enabled ? "✓" : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
