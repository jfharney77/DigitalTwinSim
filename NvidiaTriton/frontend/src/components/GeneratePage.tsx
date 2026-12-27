import { useEffect, useState } from "react";
import { fetchGenerate } from "../api";
import { useLevel } from "../level";
import type { GenerateResponse, GenerateRun, SlotStrip } from "../types";
import { PrefillLab } from "./PrefillLab";
import { PrefillPanel } from "./PrefillPanel";
import "../generate.css";

// In-flight batching for a model that generates (#generate, DCI-119). The
// backend runs both schedulers over seeded requests (backend/app/generate.py)
// and this page draws the answer. It computes nothing of its own.

const V1 = "V1";
const INFLIGHT = "inflight_fused_batching";
const STRATEGY_NAME: Record<string, string> = {
  [V1]: "V1, read as run to completion",
  [INFLIGHT]: "inflight_fused_batching",
};

const n = (x: number, digits = 0) =>
  x.toLocaleString("en-US", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
const pct = (x: number) => `${n(100 * x)}%`;

function Strip({ strip }: { strip: SlotStrip }) {
  const rowH = 14;
  const gap = 3;
  const w = 1000;
  const h = strip.rows.length * (rowH + gap);
  const scale = w / strip.steps;
  return (
    <svg
      className="slot-strip tw-viz"
      viewBox={`0 0 ${w} ${h}`}
      role="img"
      aria-label={`${strip.tritonMaxBatchSize} slots over the first ${n(strip.steps)} decode steps under ${strip.batchingStrategy}: ${n(strip.emptyCells)} empty slot-steps`}
      data-strategy={strip.batchingStrategy}
      data-empty={strip.emptyCells}
    >
      {strip.rows.map((row, k) =>
        row.map((seg) => (
          <rect
            key={`${k}-${seg.start}`}
            className={seg.request < 0 ? "slot-empty" : "slot-used"}
            x={seg.start * scale}
            y={k * (rowH + gap)}
            width={Math.max(seg.steps * scale - (seg.request < 0 ? 0 : 0.6), 0.4)}
            height={rowH}
            style={seg.request < 0 ? undefined : { fill: `var(--viz-${(seg.request % 6) + 1})` }}
          >
            <title>
              {seg.request < 0
                ? `slot ${k + 1}: empty for ${seg.steps} steps`
                : `slot ${k + 1}: request ${seg.request + 1}, ${seg.steps} steps`}
            </title>
          </rect>
        )),
      )}
    </svg>
  );
}

function RunRow({ r, label }: { r: GenerateRun; label?: string }) {
  return (
    <tr>
      <th scope="row">{label ?? STRATEGY_NAME[r.batchingStrategy]}</th>
      <td>{r.tritonMaxBatchSize}</td>
      <td>{r.load === 1 ? "saturated" : pct(r.load)}</td>
      <td>{pct(r.occupancy)}</td>
      <td>{n(r.tokensPerS)}</td>
      <td>{r.load === 1 ? "—" : n(r.meanS, 2)}</td>
      <td>{r.load === 1 ? "—" : n(r.p99S, 2)}</td>
      <td>{r.load === 1 ? "—" : n(r.meanShortS, 2)}</td>
      <td>{r.requestsDropped}</td>
    </tr>
  );
}

const HEAD = (
  <thead>
    <tr>
      <th scope="col">batching_strategy</th>
      <th scope="col">triton_max_batch_size</th>
      <th scope="col">Load</th>
      <th scope="col">Slots used</th>
      <th scope="col">Tokens a second</th>
      <th scope="col">Mean (s)</th>
      <th scope="col">p99 (s)</th>
      <th scope="col">Short replies, mean (s)</th>
      <th scope="col">Dropped</th>
    </tr>
  </thead>
);

export function GeneratePage() {
  const [data, setData] = useState<GenerateResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [strategy, setStrategy] = useState(V1);
  const level = useLevel();

  useEffect(() => {
    fetchGenerate()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  if (error) {
    return (
      <div className="stage">
        <div className="mini an-error">{error}</div>
      </div>
    );
  }
  if (!data) return <div className="stage" />;

  const strip = data.strips.find((s) => s.batchingStrategy === strategy) ?? data.strips[0];
  const c = data.config;

  return (
    <>
      <div className="an-hero">
        <h2>For a model that writes, the batch should not wait for its longest reply</h2>
        <p>{data.note}</p>
      </div>
      <div className="stage">
        <div className="an-card generate-card">
          <div className="generate-strategies" role="group" aria-label="batching_strategy">
            {[V1, INFLIGHT].map((s) => (
              <button
                key={s}
                className={s === strategy ? "active" : ""}
                aria-pressed={s === strategy}
                onClick={() => setStrategy(s)}
              >
                {STRATEGY_NAME[s]}
              </button>
            ))}
          </div>
          <p className="generate-strip-note">
            {strip.tritonMaxBatchSize} slots, one row each, over the first{" "}
            {n(strip.steps)} decode steps with every request already queued. Each
            colour run is one request; a blank run is an empty slot.{" "}
            <strong className="generate-empty">
              {n(strip.emptyCells)} empty slot-steps
            </strong>
            .
          </p>
          <Strip strip={strip} />

          <div className="generate-table-wrap" tabIndex={0} role="region" aria-label="Both schedulers">
            <table className="generate-table">
              <caption>
                Saturated ({n(c.saturatedRequests)} requests at once) and open
                loop ({n(c.openLoopRequests)} Poisson arrivals at a share of
                run to completion’s capacity). Short replies are {c.shortReply}{" "}
                tokens or fewer.
              </caption>
              {HEAD}
              <tbody>
                {[...data.saturated, ...data.openLoop].map((r) => (
                  <RunRow
                    key={`${r.batchingStrategy}-${r.tritonMaxBatchSize}-${r.load}`}
                    r={r}
                  />
                ))}
              </tbody>
            </table>
          </div>

          <h3>When the KV cache is the limit</h3>
          <p className="generate-strip-note">
            In flight with {c.kvBatch} slots at {pct(c.kvLoad)} load and
            max_tokens_in_paged_kv_cache = {n(c.kvTokens)}: room for{" "}
            {n(c.kvTokens / (c.promptTokens + c.maxTokens))} requests at their
            largest context. A paused sequence resumes at no cost here, because
            prefill is not modelled, which flatters max_utilization. The last
            section prices the prompt’s pass and a resume.
          </p>
          <div className="generate-table-wrap" tabIndex={0} role="region" aria-label="KV cache policies">
            <table className="generate-table generate-kv">
              <thead>
                <tr>
                  <th scope="col">batch_scheduler_policy</th>
                  <th scope="col">Mean (s)</th>
                  <th scope="col">p99 (s)</th>
                  <th scope="col">Cache, peak tokens</th>
                  <th scope="col">Live sequences, mean</th>
                  <th scope="col">Pauses</th>
                  <th scope="col">Tokens to rebuild</th>
                </tr>
              </thead>
              <tbody>
                {data.kv.map((k) => (
                  <tr key={k.batchSchedulerPolicy}>
                    <th scope="row">{k.batchSchedulerPolicy}</th>
                    <td>{n(k.run.meanS, 2)}</td>
                    <td>{n(k.run.p99S, 2)}</td>
                    <td>{n(k.peakCacheTokens)}</td>
                    <td>{n(k.meanLiveSequences, 1)}</td>
                    <td>{n(k.pauses)}</td>
                    <td>{n(k.recomputedTokens)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <p className="mini">
            One decode step reads the weights once and each live sequence’s KV
            cache once: {n(c.stepMs8, 2)} ms with 8 sequences at mid-reply and{" "}
            {n(c.stepMs32, 2)} ms with 32. NVIDIA’s: the parameter names and
            what they mean (TensorRT-LLM backend model configuration) and the
            H100 SXM’s 3.35 TB/s of memory bandwidth. Illustrative: the{" "}
            {n(c.weightBytes / 1e9)} GB of weights, {n(c.kvBytesPerToken)} bytes of
            KV cache per token, the {c.promptTokens}-token prompt and replies of{" "}
            {c.replyMin} to {c.replyMax} tokens. The closed form for run to
            completion’s slot use is {pct(c.expectedOccupancy8)} at 8 and{" "}
            {pct(c.expectedOccupancy32)} at 32.
          </p>

          <PrefillPanel />
          <PrefillLab />
        </div>
      </div>
    </>
  );
}
