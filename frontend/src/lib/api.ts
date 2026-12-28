const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API ${path} failed (${res.status}): ${body}`);
  }
  return res.json();
}

export interface EvaluateRequest {
  application: string;
  model: string;
  user_input: string;
  ai_response: string;
  input_tokens: number;
  output_tokens: number;
  latency_ms: number;
  user_type?: string;
}

export interface EvaluateResponse {
  interaction_id: string;
  decision: string;
  risk: {
    performance_risk: number;
    cost_risk: number;
    responsibility_risk: number;
    anomaly_risk: number;
    model_probability: number;
    unified_risk_score: number;
  };
  expected_vs_actual: Record<string, number>;
  pii_detected: boolean;
  pii_findings: any[];
  high_impact_action: boolean;
  policy_violation: boolean;
  anomaly_flag: boolean;
  anomaly_score: number;
  problem_probability: number;
  triggered_policies: { policy_id: string; reason: string; action: string; severity: string }[];
  explanation: {
    contributions: { factor: string; contribution: number }[];
    final_risk_score: number;
  };
  suggested_response?: string;
  notes: string[];
}

export const api = {
  health: () => request<any>("/health"),
  riskProfile: () => request<any>("/risk-profile"),
  dashboardSummary: () => request<any>("/dashboard/summary"),
  evaluate: (payload: EvaluateRequest) =>
    request<EvaluateResponse>("/evaluate", { method: "POST", body: JSON.stringify(payload) }),
  interactions: (limit = 50) => request<any[]>(`/interactions?limit=${limit}`),
  incidents: (params: Record<string, string> = {}) => {
    const qs = new URLSearchParams(params).toString();
    return request<any[]>(`/incidents${qs ? `?${qs}` : ""}`);
  },
  drift: () => request<any>("/drift"),
  feedback: (payload: { interaction_id: string; feedback_type: string; comment?: string }) =>
    request<any>("/feedback", { method: "POST", body: JSON.stringify(payload) }),
  policies: () => request<any[]>("/policies"),
  addPolicy: (payload: any) => request<any>("/policies", { method: "POST", body: JSON.stringify(payload) }),
  recalculateProfile: () => request<any>("/profile/recalculate", { method: "POST" }),
  dataScienceSummary: () => request<any>("/data-science/summary"),
};

export { API_BASE_URL };
