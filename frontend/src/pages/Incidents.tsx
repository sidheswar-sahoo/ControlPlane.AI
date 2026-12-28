import { useEffect, useState } from "react";
import { api } from "../lib/api";
import DecisionBadge from "../components/DecisionBadge";

export default function Incidents() {
  const [incidents, setIncidents] = useState<any[] | null>(null);
  const [filters, setFilters] = useState<{ decision: string; incident_type: string; application: string }>({
    decision: "",
    incident_type: "",
    application: "",
  });
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    const params: Record<string, string> = {};
    Object.entries(filters).forEach(([k, v]) => v && (params[k] = v));
    api
      .incidents(params)
      .then(setIncidents)
      .catch((e) => setError(String(e)));
  };

  useEffect(load, [filters]);

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold">Incidents</h1>
        <p className="text-cp-muted text-sm mt-1">All non-ALLOW or anomalous interactions, with filters.</p>
      </header>

      <div className="cp-card flex gap-3">
        <select
          className="cp-input w-auto"
          value={filters.decision}
          onChange={(e) => setFilters({ ...filters, decision: e.target.value })}
        >
          <option value="">All Decisions</option>
          {["MONITOR", "MODIFY", "BLOCK", "HUMAN_REVIEW"].map((d) => (
            <option key={d} value={d}>
              {d}
            </option>
          ))}
        </select>
        <select
          className="cp-input w-auto"
          value={filters.incident_type}
          onChange={(e) => setFilters({ ...filters, incident_type: e.target.value })}
        >
          <option value="">All Types</option>
          {["pii", "high_impact", "cost_anomaly", "performance", "general"].map((t) => (
            <option key={t} value={t}>
              {t.replace("_", " ")}
            </option>
          ))}
        </select>
        <input
          className="cp-input w-auto"
          placeholder="Application"
          value={filters.application}
          onChange={(e) => setFilters({ ...filters, application: e.target.value })}
        />
      </div>

      <div className="cp-card">
        {error && <div className="text-red-400 text-sm">{error}</div>}
        {!incidents ? (
          <div className="text-cp-muted text-sm">Loading…</div>
        ) : incidents.length === 0 ? (
          <div className="text-cp-muted text-sm">
            No incidents match these filters yet — run some Live Evaluation scenarios first.
          </div>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-cp-muted border-b border-cp-border">
                <th className="pb-2 font-normal">Time</th>
                <th className="pb-2 font-normal">Application</th>
                <th className="pb-2 font-normal">Risk</th>
                <th className="pb-2 font-normal">Type</th>
                <th className="pb-2 font-normal">Decision</th>
                <th className="pb-2 font-normal">Status</th>
              </tr>
            </thead>
            <tbody>
              {incidents.map((i) => (
                <tr key={i.id} className="border-b border-cp-border/50 hover:bg-cp-panel2/50">
                  <td className="py-2 text-cp-muted">{new Date(i.created_at).toLocaleString()}</td>
                  <td className="py-2">{i.application}</td>
                  <td className="py-2">{i.risk_score?.toFixed?.(1) ?? i.risk_score}</td>
                  <td className="py-2 capitalize">{i.incident_type?.replace("_", " ")}</td>
                  <td className="py-2">
                    <DecisionBadge decision={i.decision} />
                  </td>
                  <td className="py-2 text-cp-muted capitalize">{i.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
