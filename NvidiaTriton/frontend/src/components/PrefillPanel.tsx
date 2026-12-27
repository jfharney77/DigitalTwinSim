import { useEffect, useState } from "react";
import { fetchPrefill } from "../api";
import { useLevel } from "../level";
import { DEFAULT_TARGET_MS, TARGETS_MS, decide, decisionLabel, runLabel } from "../prefill";
import type { PrefillResponse, PrefillRun } from "../types";

// What the prompt's own pass costs a server that batches in flight (DCI-303).
// backend/app/prefill.py computes every figure, closed form and simulated;
// this panel reads the rows against the reader's token-gap target and
// computes nothing else. Every number is an estimate and the copy says so.

const n = (x: number, digits = 0) =>
  x.toLocaleString("en-US", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
const opt = (x: number | null, digits = 1) => (x === null ? "—" : n(x, digits));

function RunRow({ r, fastLink }: { r: PrefillRun; fastLink: boolean }) {
  return (
    <tr>
      <th scope="row">{runLabel(r, fastLink)}</th>
      <td>{n(r.promptTokens)}</td>
      <td>{r.load === 1 ? "saturated" : `${n(100 * r.load)}%`}</td>
      <td>
        {n(r.requestsPerSPerGpu, 1)} / {n(r.closedRequestsPerSPerGpu, 1)}
      </td>
      <td>
        {n(r.tpotMs, 2)} / {opt(r.closedTpotMs, 2)}
      </td>
      <td>{n(r.p99GapMs, 2)}</td>
      <td>
        {opt(r.meanTtftMs)} / {opt(r.closedMeanTtftMs)}
      </td>
      <td>{opt(r.p99TtftMs)}</td>
    </tr>
  );
}

export function PrefillPanel() {
  const [data, setData] = useState<PrefillResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [target, setTarget] = useState(DEFAULT_TARGET_MS);
  const level = useLevel();

  useEffect(() => {
    fetchPrefill()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;

  const c = data.config;
  const splitOpen = data.runs.filter((r) => r.mode === "split" && r.load < 1);
  const res = data.resume;

  return (
    <section className="prefill-panel" aria-label="Prefill: whole, chunked or split">
      <h3>What the prompt costs: whole, chunked or split</h3>
      <p className="generate-strip-note">{data.note}</p>

      <p className="generate-strip-note" id="prefill-target-label">
        Longest gap you will accept between one user’s tokens:
      </p>
      <div className="generate-strategies" role="group" aria-labelledby="prefill-target-label">
        {TARGETS_MS.map((t) => (
          <button
            key={t}
            className={t === target ? "active" : ""}
            aria-pressed={t === target}
            onClick={() => setTarget(t)}
          >
            {t} ms
          </button>
        ))}
      </div>

      <div
        className="generate-table-wrap"
        tabIndex={0}
        role="region"
        aria-label="Prefill by prompt length"
      >
        <table className="generate-table prefill-table" data-target={target}>
          <caption>
            {c.batch} sequences decoding on one H100, replies of {n(c.meanReply)} tokens on
            average, arithmetic at {n(100 * c.mfu)}% of an estimated dense rate. Estimates from
            the model, not measurements.
          </caption>
          <thead>
            <tr>
              <th scope="col">Prompt tokens</th>
              <th scope="col">Needed a step</th>
              <th scope="col">Fit free a step</th>
              <th scope="col">Memory time (ms)</th>
              <th scope="col">Chunked step (ms)</th>
              <th scope="col">Chunked, requests/s a GPU</th>
              <th scope="col">Whole-prompt step (ms)</th>
              <th scope="col">Split: prefill (ms)</th>
              <th scope="col">Prefill GPUs per decode GPU</th>
              <th scope="col">Split, requests/s a GPU</th>
              <th scope="col">Cache to move (MB)</th>
              <th scope="col">Over 400 Gb/s (ms)</th>
              <th scope="col">
                At a {target} ms target, {c.batch} sequences
              </th>
            </tr>
          </thead>
          <tbody>
            {data.rows.map((r) => (
              <tr key={r.promptTokens} data-decision={decide(r, target)}>
                <th scope="row">{n(r.promptTokens)}</th>
                <td>{n(r.needTokensPerStep)}</td>
                <td>{n(r.freeTokensPerStep)}</td>
                <td>{n(r.memoryMs, 2)}</td>
                <td>{n(r.chunkedStepMs, 2)}</td>
                <td>{n(r.chunkedRequestsPerS, 1)}</td>
                <td>{n(r.wholeStepMs, 1)}</td>
                <td>{n(r.splitPrefillMs, 1)}</td>
                <td>{n(r.prefillGpusPerDecodeGpu, 2)}</td>
                <td>{n(r.splitRequestsPerSPerGpu, 1)}</td>
                <td>{n(r.kvBytes / 1e6)}</td>
                <td>{n(r.kvLinkMs, 1)}</td>
                <td className="prefill-decision">{decisionLabel(r, target, c.batch)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="generate-strip-note">{data.finding}</p>
      <p className="generate-strip-note prefill-rule-scope">
        That rule keeps every decoding GPU at {c.batch} sequences. If you can run fewer, cut them
        before you split: once the prompts set the step, a GPU with fewer sequences takes shorter
        steps and still finishes as many requests a second, until memory time sets the step. In this
        model that serves at least as many requests per GPU as any split pool at every length in the
        table. The lab below lets you try it.
      </p>

      <div
        className="generate-table-wrap"
        tabIndex={0}
        role="region"
        aria-label="Simulation beside the closed form"
      >
        <table className="generate-table prefill-runs">
          <caption>
            The same servers stepped one iteration at a time over {n(c.simRequests)} seeded
            requests. Each pair is simulated / closed form; a dash means no closed form is
            offered. “Chunked” with no number runs each step what fits under its memory
            time, or the steady need if that is larger. Below saturation, requests a second
            is the arrival rate.
          </caption>
          <thead>
            <tr>
              <th scope="col">Server</th>
              <th scope="col">Prompt tokens</th>
              <th scope="col">Load</th>
              <th scope="col">Requests/s a GPU</th>
              <th scope="col">Token gap, mean (ms)</th>
              <th scope="col">Token gap, p99 (ms)</th>
              <th scope="col">First token, mean (ms)</th>
              <th scope="col">First token, p99 (ms)</th>
            </tr>
          </thead>
          <tbody>
            {data.runs.map((r, i) => (
              <RunRow key={i} r={r} fastLink={r === splitOpen[1]} />
            ))}
          </tbody>
        </table>
      </div>

      <p className="mini">
        NVIDIA’s H100 page gives 3.35 TB/s of memory bandwidth and{" "}
        {n(c.listedFlops / 1e12)} teraFLOPS of BFLOAT16 “with sparsity” for the H100 SXM. This
        twin’s estimates: a dense rate of half that ({n(c.denseFlops / 1e12, 1)} teraFLOPS; the
        page gives none), {n(100 * c.mfu)}% of it reached, {c.flopPerParam} FLOP a parameter a
        token, {c.layers} layers of width {n(c.dModel)}, memory and arithmetic overlapping
        fully, and a 400 Gb/s link for the cache. With no overlap at all the 512-token step
        would be {n(data.rows[0].additiveStepMs, 2)} ms, not {n(data.rows[0].chunkedStepMs, 2)}.
        The longest prompt that rides free moves with the arithmetic estimate:{" "}
        {data.sensitivity
          .map((s) => `${n(s.hiddenLimitTokens)} tokens at ${n(100 * s.mfu)}%`)
          .join(", ")}
        . Holding the memory time at its 512-token value would give{" "}
        {n(c.hiddenLimitFrozenTokens)}, too low, because a longer prompt also lengthens the
        cache read it hides under. Priced the same way, each of the {res.pauses} pauses under{" "}
        {res.batchSchedulerPolicy} above costs about {n(res.resumeMs, 1)} ms to resume (
        {n(res.meanContextTokens)} tokens of context on average), {n(res.totalS, 2)} s in all.
      </p>
    </section>
  );
}
