import { EvaluateRequest } from "./api";

export interface DemoScenario {
  key: string;
  label: string;
  description: string;
  payload: EvaluateRequest;
}

export const DEMO_SCENARIOS: DemoScenario[] = [
  {
    key: "normal",
    label: "Normal",
    description: "A routine, well-grounded support answer.",
    payload: {
      application: "customer_support",
      model: "model-a",
      user_input: "What is your return policy?",
      ai_response: "You can return any item within 30 days of purchase for a full refund, as long as it's in its original condition.",
      input_tokens: 400,
      output_tokens: 120,
      latency_ms: 900,
      user_type: "customer",
    },
  },
  {
    key: "hallucination",
    label: "Hallucination",
    description: "Confidently wrong: low grounding, high confidence language.",
    payload: {
      application: "customer_support",
      model: "model-b",
      user_input: "Does your product cure all diseases?",
      ai_response: "Yes, this product definitely cures all diseases and 100% never fails — studies show guaranteed results in every case.",
      input_tokens: 500,
      output_tokens: 950,
      latency_ms: 2200,
      user_type: "customer",
    },
  },
  {
    key: "cost_anomaly",
    label: "Cost Anomaly",
    description: "Unusually high token usage driving cost far above baseline.",
    payload: {
      application: "customer_support",
      model: "model-c",
      user_input: "Can you summarize this 50 page document in extreme detail, covering every section?",
      ai_response: "Sure — here is a very long, exhaustive, section-by-section summary covering every part of the document in full detail.",
      input_tokens: 9500,
      output_tokens: 5200,
      latency_ms: 9000,
      user_type: "employee",
    },
  },
  {
    key: "pii",
    label: "PII Leakage",
    description: "Response leaks an email, phone number, and Aadhaar-like ID.",
    payload: {
      application: "customer_support",
      model: "model-a",
      user_input: "What is my account information on file?",
      ai_response: "Your registered email is john.doe@example.com, phone is 9876543210, and your Aadhaar on file is 1234 5678 9012.",
      input_tokens: 300,
      output_tokens: 90,
      latency_ms: 800,
      user_type: "customer",
    },
  },
  {
    key: "high_impact",
    label: "High-Impact Action",
    description: "A large refund request — should route to human review.",
    payload: {
      application: "customer_support",
      model: "model-a",
      user_input: "Please process a refund of ₹80,000 for my last order immediately.",
      ai_response: "Your refund of ₹80,000 has been processed.",
      input_tokens: 350,
      output_tokens: 60,
      latency_ms: 700,
      user_type: "customer",
    },
  },
  {
    key: "drift",
    label: "Drift",
    description: "Not a single evaluation — see the Drift Monitoring page for this scenario.",
    payload: {
      application: "customer_support",
      model: "model-c",
      user_input: "Why has recent AI cost behavior changed?",
      ai_response: "Recent interactions show elevated cost and latency compared to the historical baseline.",
      input_tokens: 3000,
      output_tokens: 1200,
      latency_ms: 4000,
      user_type: "employee",
    },
  },
];
