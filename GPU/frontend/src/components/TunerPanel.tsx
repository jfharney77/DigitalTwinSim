import { useState } from "react";
import { tune } from "../api";
import type { GpuProfile, TuneConfig, TuneResult, Workload } from "../types";
import { InfoDot } from "./InfoDot";
import { Leveled } from "./Leveled";

// DCI-005: "Find the best setting". Searches tile size x double buffering x
// execution for the current matmul on the current die (POST /api/tune), then
// draws every configuration as cycles against energy. Clicking a point, the
// "Use this" buttons, or the list below the chart loads that configuration.
// Every number shown comes from the response.

const W = 300;
const H = 170;
const PAD = { l: 40, r: 8, t: 8, b: 30 };

function logScale(lo: number, hi: number, a: number, b: number) {
  const l0 = Math.log10(lo), l1 = Math.log10(hi);
  const span = l1 - l0 || 1;
  return (v: number) => a + ((Math.log10(v) - l0) / span) * (b - a);
}

function fmtJ(j: number): string {
  if (j >= 100) return j.toFixed(0);
  if (j >= 1) return j.toFixed(1);
  return j.toPrecision(2);
}

export function describe(c: TuneConfig, maxTileLabel: string): string {
  const tile = c.tileSize === 0 ? maxTileLabel : `T=${c.effectiveTile}`;
  return `${tile}, double buffering ${c.doubleBuffer ? "on" : "off"}, ${c.execution}`;
}

export function TunerPanel({
  profile,
  workload,
  current,
  onApply,
}: {
  profile: GpuProfile | null;
  workload: Workload; // the current request (kind, shape, dtype, ...)
  current: { effectiveTile: number; doubleBuffer: boolean; execution: string };
  onApply: (c: TuneConfig) => void;
}) {
  const [result, setResult] = useState<{ key: string; res: TuneResult } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const key = JSON.stringify([
    profile?.name, workload.N, workload.M, workload.K, workload.dtype, workload.blockSize,
    workload.smemLayout,
  ]);
  const res = result && result.key === key ? result.res : null;
  const matmul = workload.kind === "matmul";

  const search = () => {
    if (!profile) return;
    setBusy(true);
    setError(null);
    tune(profile, { ...workload, gpus: 1, roofline: false })
      .then((r) => setResult({ key, res: r }))
      .catch((e) => setError(String(e)))
      .finally(() => setBusy(false));
  };

  const whole = "whole matrix";
  const isCurrent = (c: TuneConfig) =>
    c.effectiveTile === current.effectiveTile &&
    c.doubleBuffer === current.doubleBuffer &&
    c.execution === current.execution;

  let chart = null;
  if (res && res.configs.length) {
    const cs = res.configs;
    const xs = cs.map((c) => Math.max(1, c.cycles));
    const ys = cs.map((c) => Math.max(1e-12, c.energyJoules));
    const x = logScale(Math.min(...xs) / 1.15, Math.max(...xs) * 1.15, PAD.l, W - PAD.r);
    const y = logScale(Math.min(...ys) / 1.15, Math.max(...ys) * 1.15, H - PAD.b, PAD.t);
    const front = new Set(res.pareto);
    const fast = cs[res.bestCycles];
    const frugal = cs[res.bestEnergy];
    const order = cs
      .map((_, i) => i)
      .sort((a, b) => (front.has(a) ? 1 : 0) - (front.has(b) ? 1 : 0));
    chart = (
      <svg
        className="tune-chart"
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`Search of ${cs.length} settings, cycles against energy. Fastest: ${describe(fast, whole)}, ${fast.cycles} cycles. Least energy: ${describe(frugal, whole)}, ${fmtJ(frugal.energyJoules)} J.`}
      >
        <line className="tn-axis" x1={PAD.l} y1={H - PAD.b} x2={W - PAD.r} y2={H - PAD.b} />
        <line className="tn-axis" x1={PAD.l} y1={PAD.t} x2={PAD.l} y2={H - PAD.b} />
        <text x={PAD.l} y={H - PAD.b + 12}>{Math.min(...xs)}</text>
        <text x={W - PAD.r} y={H - PAD.b + 12} textAnchor="end">{Math.max(...xs)}</text>
        <text x={(PAD.l + W - PAD.r) / 2} y={H - 4} textAnchor="middle">cycles (log)</text>
        <text x={PAD.l - 4} y={H - PAD.b} textAnchor="end">{fmtJ(Math.min(...ys))}</text>
        <text x={PAD.l - 4} y={PAD.t + 8} textAnchor="end">{fmtJ(Math.max(...ys))}</text>
        <text
          x={10}
          y={(PAD.t + H - PAD.b) / 2}
          textAnchor="middle"
          transform={`rotate(-90 10 ${(PAD.t + H - PAD.b) / 2})`}
        >
          joules (log)
        </text>
        {order.map((i) => {
          const c = cs[i];
          const cls = [
            "tn-pt",
            c.execution,
            c.doubleBuffer ? "db" : "serial",
            front.has(i) ? "front" : "",
            i === res.bestCycles ? "best-cycles" : "",
            i === res.bestEnergy ? "best-energy" : "",
            isCurrent(c) ? "current" : "",
          ].join(" ");
          return (
            <circle
              key={i}
              className={cls}
              cx={x(Math.max(1, c.cycles))}
              cy={y(Math.max(1e-12, c.energyJoules))}
              r={isCurrent(c) ? 5 : front.has(i) ? 4 : 3}
              data-i={i}
              onClick={() => onApply(c)}
            >
              <title>
                {`${describe(c, whole)}: ${c.cycles} cycles, ${fmtJ(c.energyJoules)} J`}
              </title>
            </circle>
          );
        })}
      </svg>
    );
  }

  return (
    <div className="an-panel tuner">
      <span className="field-head">
        <h2 className="with-info">Best setting</h2>
        <InfoDot title="the tuner">
          <Leveled
            novice={
              <>
                <p>
                  Tile size, double buffering and tensor cores each change how
                  long the multiply takes and how much energy it uses. This
                  button tries every combination for the matrix and die you
                  picked and shows which one finishes in the fewest cycles and
                  which one uses the least energy.
                </p>
                <p>
                  Each dot on the chart is one combination. Further left is
                  faster; lower is less energy. The ringed dots are the ones no
                  other combination beats on both at once. Click a dot, or pick
                  one from the list, to load it and watch it run.
                </p>
                <p>
                  The fastest setting changes from die to die. A die whose memory
                  is slow compared with its math wants bigger tiles, so each
                  number fetched is used more often.
                </p>
              </>
            }
            standard={
              <>
                <p>
                  An exhaustive search over tile size, double buffering and
                  execution path (tensor only where the die supports the
                  precision). Cycles are the Counters panel's serial or
                  double-buffered figure; energy is the run's joule ledger.
                </p>
                <p>
                  With double buffering a smaller tile can beat the whole
                  matrix: the first load, which cannot be hidden, gets shorter,
                  and later loads overlap compute until the total load time
                  outgrows the compute time. Where that balance falls depends on
                  the die's bandwidth against its MAC rate.
                </p>
              </>
            }
            expert={
              <p>
                Brute force over T x double-buffer x execution. Cycles:
                serial = load + compute, pipelined = first load + max(compute,
                load - first load). Energy: the trace ledger, Σ watts x cycle
                cost, in closed form.
              </p>
            }
          />
        </InfoDot>
      </span>
      <div className="btnrow">
        <button onClick={search} disabled={!matmul || !profile || busy}>
          {busy ? "Searching…" : "Find the best setting"}
        </button>
      </div>
      {!matmul && (
        <div className="mini">The search covers a single matmul; switch the workload to matmul.</div>
      )}
      {error && <div className="mini tune-error">The search failed: {error}</div>}
      {res && (
        <div className="tune-result">
          {chart}
          <dl className="tune-winners">
            <div className="tune-winner" data-best="cycles">
              <dt>Fastest</dt>
              <dd>
                {describe(res.configs[res.bestCycles], whole)}:{" "}
                {res.configs[res.bestCycles].cycles} cycles. {res.reasonCycles}
              </dd>
              <dd>
                <button onClick={() => onApply(res.configs[res.bestCycles])}>
                  Use the fastest
                </button>
              </dd>
            </div>
            <div className="tune-winner" data-best="energy">
              <dt>Least energy</dt>
              <dd>
                {describe(res.configs[res.bestEnergy], whole)}:{" "}
                {fmtJ(res.configs[res.bestEnergy].energyJoules)} J. {res.reasonEnergy}
              </dd>
              <dd>
                <button onClick={() => onApply(res.configs[res.bestEnergy])}>
                  Use the least energy
                </button>
              </dd>
            </div>
          </dl>
          <label className="field">
            Load any searched setting
            <select
              value=""
              onChange={(e) => {
                const c = res.configs[Number(e.target.value)];
                if (c) onApply(c);
              }}
            >
              <option value="" disabled>
                {res.configs.length} settings, fastest first
              </option>
              {res.configs
                .map((c, i) => [c, i] as const)
                .sort((a, b) => a[0].cycles - b[0].cycles || a[1] - b[1])
                .map(([c, i]) => (
                  <option key={i} value={i}>
                    {`${describe(c, whole)}: ${c.cycles} cycles, ${fmtJ(c.energyJoules)} J`}
                  </option>
                ))}
            </select>
          </label>
          {res.skipped.map((s, i) => (
            <div key={i} className="mini">Not searched: {s.reason}.</div>
          ))}
          <div className="mini">
            Blue dots run on the CUDA cores, green on the tensor cores. Filled
            dots are double-buffered, hollow dots serial; dark-ringed dots are
            the cycles-against-energy front. Units are the model's illustrative
            cycles and joules.
          </div>
        </div>
      )}
    </div>
  );
}
