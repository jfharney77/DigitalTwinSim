// Deadline or buffer (DCI-203): the same loop with the model called every h
// ticks and the last chunk of actions played meanwhile. Every number comes
// from GET /api/chunking; this only picks the row for the chosen h.
import { useEffect, useRef, useState } from "react";
import { fetchChunking } from "../api";
import { useLevel } from "../level";
import type { ChunkingResponse, ChunkPlan } from "../types";

const QUICK = [1, 2, 4, 8, 16];

function percent(p: number): string {
  if (p >= 0.9995) return "over 99.9%";
  if (p >= 0.001) return `${(p * 100).toFixed(1)}%`;
  if (p === 0 || p < 1e-12) return "under 1 in a trillion";
  return `1 in ${Math.round(1 / p).toLocaleString("en-US")}`;
}

function verdict(plan: ChunkPlan): string {
  if (!plan.feasible) return "no: calls overlap";
  if (plan.runsDry) return "no: buffer runs dry";
  return "yes";
}

export function ChunkingPanel() {
  const [data, setData] = useState<ChunkingResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [h, setH] = useState(2);
  const level = useLevel();
  const root = useRef<HTMLElement>(null);

  useEffect(() => {
    fetchChunking()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  // #chunking opens the loop page at this card.
  useEffect(() => {
    const show = () => {
      if (window.location.hash === "#chunking") {
        root.current?.scrollIntoView({ block: "start" });
      }
    };
    if (data) show();
    window.addEventListener("hashchange", show);
    return () => window.removeEventListener("hashchange", show);
  }, [data]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;

  return (
    <section className="an-card chunking" ref={root}>
      <h2>Deadline or buffer</h2>
      <p>{data.intro}</p>

      <label className="field">
        <span>
          Re-plan every <strong>{h}</strong> {h === 1 ? "tick" : "ticks"} (
          {(h * data.periodMs).toLocaleString("en-US")} ms). NVIDIA's tools
          execute {data.evalDefaultHorizon} actions per call by default,{" "}
          {data.realtimeHorizon} for real-time use.
        </span>
        <input
          type="range"
          aria-label="re-plan every h ticks"
          min={1}
          max={data.horizon}
          value={h}
          onChange={(e) => setH(Number(e.target.value))}
        />
      </label>
      <div className="btnrow chunk-quick">
        {QUICK.map((q) => (
          <button
            key={q}
            className={q === h ? "primary" : ""}
            aria-pressed={q === h}
            onClick={() => setH(q)}
          >
            {q}
          </button>
        ))}
      </div>

      <div className="chunk-scroll">
        <table className="chunk-table chunk-plans">
          <thead>
            <tr>
              <th>inference time</th>
              <th>ticks missed, synchronous</th>
              <th>runs at h = {h}</th>
              <th>GPU duty</th>
              <th>module power</th>
              <th>observation age, mean / max</th>
            </tr>
          </thead>
          <tbody>
            {data.modes.map((m) => {
              const plan = m.plans[h - 1];
              const miss = m.syncMisses.find((s) => s.sigma === data.sigma);
              const runs = plan.feasible && !plan.runsDry;
              return (
                <tr key={m.id} title={m.basis}>
                  <td>
                    {m.label}: {m.inferenceMs.toFixed(1)} ms, {m.horizon}{" "}
                    actions
                  </td>
                  <td>{miss ? percent(miss.missProbability) : "—"}</td>
                  <td className={runs ? "" : "cf-bad"}>{verdict(plan)}</td>
                  <td>{runs ? `${Math.round(plan.gpuDuty * 100)}%` : "—"}</td>
                  <td>
                    {runs ? `${plan.averageWatts!.toFixed(1)} W` : "—"}
                  </td>
                  <td>
                    {runs ? `${plan.meanAgeMs} / ${plan.maxAgeMs} ms` : "—"}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p className="mini">
        Synchronous misses assume a log-normal spread of {data.sigma}, an
        estimate. NVIDIA prints a standard deviation of{" "}
        {(data.sigmaFromNvidiaSpread * 100).toFixed(1)}% of the mean over 20
        calls. The longest call one tick can hold is {data.syncLimitMs} ms. If
        slow spells last (state correlation{" "}
        {data.correlation[data.correlation.length - 1].persistence}, an
        illustrative hot and cool model), the miss rate is unchanged and the
        mean run of misses grows from{" "}
        {data.correlation[0].meanRunTicks.toFixed(2)} to{" "}
        {data.correlation[data.correlation.length - 1].meanRunTicks.toFixed(2)}{" "}
        ticks.
      </p>

      <div className="chunk-scroll">
        <table className="chunk-table">
          <thead>
            <tr>
              <th>chunk and action rate</th>
              <th>longest h, 39.9 ms</th>
              <th>longest h, 70W</th>
            </tr>
          </thead>
          <tbody>
            {data.buffers.map((b) => (
              <tr key={b.label} title={b.basis}>
                <td>{b.label}</td>
                <td>{b.maxHMaxn}</td>
                <td>{b.maxH70w}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p className="mini">{data.assumptions}</p>
      <p className="mini">{data.ageNote}</p>
      <p className="mini chunk-sources">
        {data.sources.map((s) => (
          <a key={s.url} href={s.url} target="_blank" rel="noreferrer">
            {s.label}
          </a>
        ))}
      </p>
    </section>
  );
}
