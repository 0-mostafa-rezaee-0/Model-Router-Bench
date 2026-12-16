"use client";

import { useEffect, useState } from "react";
import { getExamples, route, type Example, type RouteResponse } from "@/lib/api";

const POLICIES = ["agreement", "agreement-parallel", "cascade", "rules-baseline", "small-local-3b", "small-api", "mid-api", "large-api"];

export default function Playground() {
  const [text, setText] = useState("");
  const [policy, setPolicy] = useState("agreement");
  const [examples, setExamples] = useState<Example[]>([]);
  const [result, setResult] = useState<RouteResponse | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    getExamples()
      .then((all) => setExamples(all.filter((_, i) => i % 4 === 0)))
      .catch(() => setError("The API is not running, so the playground is off. Start it with uvicorn (see README)."));
  }, []);

  async function submit() {
    setBusy(true);
    setError("");
    try {
      setResult(await route(text, policy));
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="card">
      <textarea value={text} onChange={(e) => setText(e.target.value)} placeholder="Paste an order request..." />
      <div className="row">
        <select value={policy} onChange={(e) => setPolicy(e.target.value)}>
          {POLICIES.map((p) => (
            <option key={p}>{p}</option>
          ))}
        </select>
        <button className="primary" disabled={busy || text.trim().length < 5} onClick={submit}>
          {busy ? "Routing..." : "Route"}
        </button>
        {examples.map((ex) => (
          <button key={ex.id} className="chip" onClick={() => setText(ex.text)}>
            {ex.id} · {ex.difficulty}
          </button>
        ))}
      </div>
      {error && <p className="bad small">{error}</p>}
      {result && (
        <>
          <p>
            Answered by <b>{result.answered_by}</b> · ${result.cost_usd.toFixed(6)} · {result.latency_ms.toFixed(0)} ms
          </p>
          <pre>{JSON.stringify(result.output, null, 2)}</pre>
          <ol className="trace">
            {result.attempts.map((a, i) => (
              <li key={i}>
                <span className={a.accepted ? "ok" : "bad"}>{a.accepted ? "accepted" : "escalated"}</span>{" "}
                {a.model}
                {a.issues.length > 0 && <span className="muted small"> ({a.issues.join("; ")})</span>}
              </li>
            ))}
          </ol>
        </>
      )}
    </div>
  );
}
