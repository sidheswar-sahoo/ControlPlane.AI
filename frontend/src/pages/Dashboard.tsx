import { useEffect, useState } from "react";
import { api } from "../lib/api";
import StatCard from "../components/StatCard";
import DecisionBadge from "../components/DecisionBadge";
import RiskGauge from "../components/RiskGauge";
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip } from "recharts";

const COLORS: Record<string, string> = {
  ALLOW: "#3ddc97",
  MONITOR: "#5b8def",
  MODIFY: "#f5a623",
  BLOCK: "#f2545b",
  HUMAN_REVIEW: "#a855f7",
};

export default function Dashboard() {
  const [summary, setSummary] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .dashboardSummary()
      .then(setSummary)
      .catch((e) => setError(String(e)));
  }, []);

  if (error) {
    return (
      <div className="cp-card border-red-500/30">
        <div className="text-red-400 font-semibold mb-2">Could not reach backend</div>
        <div className="text-sm text-cp-muted">{error}</div>
        <div className="text-sm text-cp-muted mt-2">
          Start the backend with <code className="text-cp-accent">uvicorn backend.main:app --reload</code>, then
          refresh.
        </div>
      </div>
    );
  }

  if (!summary) return <div className="text-cp-muted">Loading dashboard…</div>;

  const pieData = Object.entries(summary.risk_distribution || {}).map(([k, v]) => ({
    name: k,
    value: v as number,
  }));

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold">AI Control Center</h1>
        <p className="text-cp-muted text-sm mt-1">
          Real-time governance overview for the Customer Support AI profile.
        </p>
      </header>

      <div className="grid grid-cols-4 gap-4">
        <StatCard label="AI Health Score" value={summary.ai_health_score} accent="text-cp-accent" />
        <StatCard label="Total Interactions" value={summary.total_interactions} />
        <StatCard label="Avg Unified Risk" value={summary.avg_unified_risk_score} />
        <StatCard label="Anomaly Rate" value={`${summary.anomaly_rate}%`} />
      </div>

      <div className="grid grid-cols-3 gap-6">
        <div className="cp-card col-span-1 flex flex-col items-center justify-center">
          <div className="cp-label mb-3">AI Health</div>
          <RiskGauge score={100 - summary.ai_health_score} />
          <div className="text-xs text-cp-muted mt-4 text-center">
            Lower is healthier. Score reflects average unified risk across evaluated interactions.
          </div>
        </div>

        <div className="cp-card col-span-2">
          <div className="cp-label mb-3">Decision Distribution</div>
          {pieData.every((d) => d.value === 0) ? (
            <div className="text-sm text-cp-muted h-[220px] flex items-center justify-center">
              No interactions evaluated yet. Try the Live Evaluation page.
            </div>
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie data={pieData} dataKey="value" nameKey="name" innerRadius={60} outerRadius={90} paddingAngle={3}>
                  {pieData.map((entry) => (
                    <Cell key={entry.name} fill={COLORS[entry.name] || "#8b98a9"} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ background: "#171f2a", border: "1px solid #232c39" }} />
              </PieChart>
            </ResponsiveContainer>
          )}
          <div className="flex flex-wrap gap-3 mt-2">
            {pieData.map((d) => (
              <div key={d.name} className="flex items-center gap-2 text-xs text-cp-muted">
                <span className="w-2.5 h-2.5 rounded-full" style={{ background: COLORS[d.name] }} />
                {d.name.replace("_", " ")}: {d.value}
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="cp-card">
        <div className="cp-label mb-3">Recent Incidents</div>
        {summary.recent_incidents?.length ? (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-cp-muted border-b border-cp-border">
                <th className="pb-2 font-normal">Time</th>
                <th className="pb-2 font-normal">Application</th>
                <th className="pb-2 font-normal">Type</th>
                <th className="pb-2 font-normal">Risk</th>
                <th className="pb-2 font-normal">Decision</th>
              </tr>
            </thead>
            <tbody>
              {summary.recent_incidents.map((i: any) => (
                <tr key={i.id} className="border-b border-cp-border/50">
                  <td className="py-2 text-cp-muted">{new Date(i.created_at).toLocaleString()}</td>
                  <td className="py-2">{i.application}</td>
                  <td className="py-2 capitalize">{i.incident_type?.replace("_", " ")}</td>
                  <td className="py-2">{i.risk_score}</td>
                  <td className="py-2">
                    <DecisionBadge decision={i.decision} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <div className="text-sm text-cp-muted">
            No incidents yet — run a few Live Evaluation demo scenarios to populate this view.
          </div>
        )}
      </div>

      <p className="text-xs text-cp-muted">{summary.note}</p>
    </div>
  );
}
