import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { BarChart, Bar, XAxis, YAxis, ResponsiveContainer, Tooltip, CartesianGrid } from "recharts";
import StatCard from "../components/StatCard";

export default function DataScience() {
  const [summary, setSummary] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .dataScienceSummary()
      .then(setSummary)
      .catch((e) => setError(String(e)));
  }, []);

  if (error) return <div className="cp-card text-red-400 text-sm">{error}</div>;
  if (!summary) return <div className="text-cp-muted">Loading…</div>;

  const toChartData = (dist: any) =>
    dist.bin_edges.slice(0, -1).map((edge: number, i: number) => ({
      bucket: edge.toFixed(2),
      count: dist.counts[i],
    }));

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold">Data Science Analytics</h1>
        <p className="text-cp-muted text-sm mt-1">
          <span className="inline-block px-2 py-0.5 rounded bg-cp-warn/15 text-cp-warn text-xs font-semibold mr-2">
            {summary.label}
          </span>
          Offline-trained model insights, computed once from historical data.
        </p>
      </header>

      <div className="grid grid-cols-4 gap-4">
        <StatCard label="Dataset Size" value={summary.dataset_size.toLocaleString()} />
        <StatCard label="Normal" value={summary.scenario_distribution.normal.toLocaleString()} accent="text-cp-accent" />
        <StatCard label="Performance Issues" value={summary.scenario_distribution.performance.toLocaleString()} accent="text-cp-warn" />
        <StatCard label="Cost Anomalies" value={summary.scenario_distribution.cost_anomaly.toLocaleString()} accent="text-cp-accent2" />
      </div>

      <div className="grid grid-cols-3 gap-6">
        <ChartCard title="Cost Distribution" data={toChartData(summary.cost_distribution)} color="#5b8def" />
        <ChartCard title="Latency Distribution" data={toChartData(summary.latency_distribution)} color="#f5a623" />
        <ChartCard title="Groundedness Distribution" data={toChartData(summary.groundedness_distribution)} color="#3ddc97" />
      </div>

      {summary.model_metrics?.accuracy !== undefined && (
        <div className="grid grid-cols-2 gap-6">
          <div className="cp-card">
            <div className="cp-label mb-3">
              Risk Model Metrics ({summary.model_metrics.model_type})
            </div>
            <div className="grid grid-cols-2 gap-3">
              <Metric label="Accuracy" value={summary.model_metrics.accuracy} />
              <Metric label="Precision" value={summary.model_metrics.precision} />
              <Metric label="Recall" value={summary.model_metrics.recall} />
              <Metric label="F1" value={summary.model_metrics.f1} />
            </div>
            <p className="text-xs text-cp-muted mt-3">{summary.model_metrics.note}</p>
          </div>

          <div className="cp-card">
            <div className="cp-label mb-3">Top Feature Importance</div>
            <div className="space-y-2">
              {Object.entries(summary.model_metrics.feature_importance || {})
                .slice(0, 6)
                .map(([k, v]) => (
                  <div key={k}>
                    <div className="flex justify-between text-xs mb-1">
                      <span className="text-cp-muted">{k}</span>
                      <span>{((v as number) * 100).toFixed(1)}%</span>
                    </div>
                    <div className="h-1.5 bg-cp-panel2 rounded overflow-hidden">
                      <div className="h-full bg-cp-accent2" style={{ width: `${(v as number) * 100 * 3}%` }} />
                    </div>
                  </div>
                ))}
            </div>
          </div>
        </div>
      )}

      {summary.model_metrics?.confusion_matrix && (
        <div className="cp-card">
          <div className="cp-label mb-3">Confusion Matrix (held-out synthetic test split)</div>
          <table className="text-sm border-collapse">
            <tbody>
              {summary.model_metrics.confusion_matrix.map((row: number[], i: number) => (
                <tr key={i}>
                  {row.map((cell, j) => (
                    <td key={j} className="border border-cp-border px-6 py-3 text-center font-mono">
                      {cell}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function ChartCard({ title, data, color }: { title: string; data: any[]; color: string }) {
  return (
    <div className="cp-card">
      <div className="cp-label mb-3">{title}</div>
      <ResponsiveContainer width="100%" height={160}>
        <BarChart data={data}>
          <CartesianGrid stroke="#232c39" vertical={false} />
          <XAxis dataKey="bucket" tick={{ fontSize: 9, fill: "#8b98a9" }} interval={1} />
          <YAxis tick={{ fontSize: 9, fill: "#8b98a9" }} />
          <Tooltip contentStyle={{ background: "#171f2a", border: "1px solid #232c39", fontSize: 12 }} />
          <Bar dataKey="count" fill={color} radius={[3, 3, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: number }) {
  return (
    <div className="bg-cp-panel2 rounded-lg p-3">
      <div className="text-[10px] text-cp-muted uppercase">{label}</div>
      <div className="text-lg font-semibold">{(value * 100).toFixed(1)}%</div>
    </div>
  );
}
