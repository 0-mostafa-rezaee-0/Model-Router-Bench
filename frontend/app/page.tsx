import Playground from "./playground";
import { getResults, type Metrics } from "@/lib/api";

const pct = (x: number) => `${(x * 100).toFixed(1)}%`;

function MetricsTable({ title, rows, bar }: { title: string; rows: Record<string, Metrics>; bar: number }) {
  return (
    <table>
      <thead>
        <tr>
          <th>{title}</th>
          <th>Field acc.</th>
          <th>Exact match</th>
          <th>Valid JSON</th>
          <th>Cost / 1k req</th>
          <th>p50 ms</th>
          <th>p95 ms</th>
        </tr>
      </thead>
      <tbody>
        {Object.entries(rows).map(([name, m]) => (
          <tr key={name} className={m.field_accuracy >= bar ? "pass" : "fail"}>
            <td>
              {name}
              {m.answered_by && (
                <div className="muted small">
                  answered by{" "}
                  {Object.entries(m.answered_by)
                    .map(([k, v]) => `${k} ${v}`)
                    .join(", ")}
                </div>
              )}
            </td>
            <td>{pct(m.field_accuracy)}</td>
            <td>{pct(m.exact_match)}</td>
            <td>{pct(m.valid_json)}</td>
            <td>${m.cost_per_1k_usd.toFixed(4)}</td>
            <td>{m.latency_p50_ms.toFixed(0)}</td>
            <td>{m.latency_p95_ms.toFixed(0)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export default async function Home() {
  const { data, live } = await getResults();
  return (
    <>
      <h1>Pick the cheapest model that is good enough</h1>
      <p className="muted">
        One task (order request → validated JSON), {data.dataset_size} labelled requests, five models from a
        free regex baseline to a frontier-size API model, and routing policies that trade cost against
        quality. Green rows clear the {pct(data.quality_bar)} field-accuracy bar.
      </p>
      <p className="muted small">
        {live ? "Live results from the API" : "Bundled snapshot (API not reachable)"} · generated{" "}
        {data.generated_at}
      </p>

      <h2>Routing policies</h2>
      <MetricsTable title="Policy" rows={data.policies} bar={data.quality_bar} />

      <h2>Single models</h2>
      <MetricsTable title="Model" rows={data.models} bar={data.quality_bar} />

      <h2>Try the router</h2>
      <Playground />
    </>
  );
}
