import { useEffect, useState } from "react";
import { DEFAULT_CACHE, fetchRegcache } from "../api";
import { useLevel } from "../level";
import type { CacheInputs, CachePlan } from "../types";

// What happens when setup returns to the data path: pin per message, a
// registration cache, pipelining, or register once. Every number is computed
// by the backend (app/regcache.py); the sliders only send the inputs.

function pct(share: number): string {
  return `${(share * 100).toFixed(1)}%`;
}

export function CachePanel() {
  const [inputs, setInputs] = useState<CacheInputs>(DEFAULT_CACHE);
  const [plan, setPlan] = useState<CachePlan | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    let stale = false;
    fetchRegcache(inputs)
      .then((p) => {
        if (stale) return;
        setPlan(p);
        setError(null);
      })
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
  }, [inputs, level]);

  // #regcache opens the trace page at this panel.
  const ready = plan !== null;
  useEffect(() => {
    if (ready && window.location.hash === "#regcache") {
      document.getElementById("regcache")?.scrollIntoView();
    }
  }, [ready]);

  const set = (patch: Partial<CacheInputs>) => setInputs((i) => ({ ...i, ...patch }));

  if (error) return <div className="mini an-error">{error}</div>;
  if (!plan) return null;

  const slider = (
    label: string,
    value: number,
    min: number,
    max: number,
    step: number,
    onChange: (v: number) => void,
    shown: string,
  ) => (
    <label className="field">
      {label}: {shown}
      <input
        type="range"
        aria-label={label}
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
      />
    </label>
  );

  return (
    <section id="regcache" className="regcache">
      <h2>{plan.title}</h2>
      <p>{plan.explanation}</p>
      <div className="regcache-controls">
        {slider("Buffers", inputs.buffers, 12, 384, 12,
          (buffers) => set({ buffers, cache: Math.min(inputs.cache, buffers) }),
          String(inputs.buffers))}
        {slider("Popularity skew (Zipf)", inputs.alpha, 0, 1.5, 0.1,
          (alpha) => set({ alpha }), inputs.alpha.toFixed(1))}
        {slider("Cache size", inputs.cache, 0, inputs.buffers, 4,
          (cache) => set({ cache }), `${inputs.cache} buffers`)}
        {slider("Message size", inputs.messageGb, 0.1, 4, 0.1,
          (messageGb) => set({ messageGb }), `${inputs.messageGb} GB`)}
        <label className="field regcache-switch">
          <input
            type="checkbox"
            checked={inputs.pipelined}
            onChange={(e) => set({ pipelined: e.target.checked })}
          />
          Pipelined: pin the next buffer while this one transfers
        </label>
      </div>
      <p className="regcache-result">
        Showing <strong>{plan.strategyLabel}</strong>: hit rate{" "}
        {Math.round(plan.hitRate * 1000) / 10}%, {plan.perMessageMs} ms a
        message, {pct(plan.linkShare)} of the link, {plan.linkGbps} Gb/s.
      </p>
      <table className="regcache-table">
        <caption>
          {plan.inputs.buffers} buffers, {plan.inputs.messageGb} GB a message,
          skew {plan.inputs.alpha} (illustrative)
        </caption>
        <thead>
          <tr>
            <th scope="col">Cache (buffers)</th>
            <th scope="col">Hit rate</th>
            <th scope="col">ms a message</th>
            <th scope="col">Link share</th>
            <th scope="col">Link share, pipelined</th>
          </tr>
        </thead>
        <tbody>
          {plan.table.map((r) => (
            <tr key={r.cacheBuffers}>
              <th scope="row">
                {r.cacheBuffers === 0
                  ? "none"
                  : r.cacheBuffers === plan.inputs.buffers
                    ? `${r.cacheBuffers} (all, pinned once)`
                    : r.cacheBuffers}
              </th>
              <td>{r.hitRate.toFixed(3)}</td>
              <td>{r.perMessageMs.toFixed(1)}</td>
              <td>{pct(r.linkShare)}</td>
              <td>{pct(r.pipelinedShare)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">
        Pipelining hides the whole pin for messages of {plan.hiddenFromGb} GB
        or more. Registering once needs the whole {plan.poolGb} GB pool to fit
        what the host can pin. Sent once, one buffer of {plan.breakEvenGb} GB
        is where setup plus RDMA matches the socket path.
      </p>
      <p className="mini">{plan.basis}</p>
    </section>
  );
}
