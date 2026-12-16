// Typed client for the Model Router Bench FastAPI backend.

import snapshot from "./snapshot.json";

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type Metrics = {
  requests: number;
  field_accuracy: number;
  exact_match: number;
  valid_json: number;
  cost_per_1k_usd: number;
  latency_p50_ms: number;
  latency_p95_ms: number;
  answered_by?: Record<string, number>;
  escalation_rate?: number;
  provider?: string;
  note?: string;
};

export type Results = {
  generated_at: string;
  dataset_size: number;
  quality_bar: number;
  cascade_order: string[];
  strongest_model: string;
  cheapest_passing_model: string;
  models: Record<string, Metrics>;
  policies: Record<string, Metrics>;
};

export type Attempt = {
  model: string;
  accepted: boolean;
  issues: string[];
  cost_usd: number;
  latency_ms: number;
};

export type RouteResponse = {
  policy: string;
  answered_by: string;
  output: Record<string, string | number | null> | null;
  cost_usd: number;
  latency_ms: number;
  attempts: Attempt[];
};

export type Example = { id: string; difficulty: string; text: string };

/** Live results from the API, or the snapshot bundled at build time (for a backend-free demo). */
export async function getResults(): Promise<{ data: Results; live: boolean }> {
  try {
    const res = await fetch(`${API_URL}/results`, { cache: "no-store" });
    if (res.ok) return { data: (await res.json()) as Results, live: true };
  } catch {
    // fall through to the snapshot
  }
  return { data: snapshot as unknown as Results, live: false };
}

export async function getExamples(): Promise<Example[]> {
  const res = await fetch(`${API_URL}/examples`, { cache: "no-store" });
  if (!res.ok) throw new Error(`API error ${res.status}`);
  return (await res.json()) as Example[];
}

export async function route(text: string, policy: string): Promise<RouteResponse> {
  const res = await fetch(`${API_URL}/route`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, policy }),
  });
  if (!res.ok) throw new Error(`API error ${res.status}`);
  return (await res.json()) as RouteResponse;
}
