import { useEffect, useRef, useState } from "react";
import { fetchMoe } from "../api";
import { useLevel } from "../level";
import type {
  DType,
  Execution,
  GpuProfile,
  MoeOp,
  MoeParams,
  MoeResponse,
} from "../types";

// DCI-208: a mixture-of-experts layer on the two dies. Every number comes from
// POST /api/moe (app/moe.py): the drawn case (4 experts, 2 per die) with its
// own trace, and the 64-expert, 8-GPU table worked in GPU/spec_moe.md.

const W = 270;
const BAR_X = 62;
const BAR_W = W - BAR_X - 30;

const DEFAULTS: MoeParams = {
  topK: 2,
  skew: 0.5,
  capacityFactor: 1,
  mode: "padded",
  placement: "index",
};

const PLACEMENTS = [
  ["index", "in order"],
  ["round_robin", "in turn"],
  ["lpt", "by load"],
] as const;

const pct = (x: number) => `${(100 * x).toFixed(x < 0.1 ? 2 : 1)}%`;

function opLabel(op: MoeOp | undefined, phase: string): string {
  if (!op) return phase === "done" ? "layer complete" : "not started";
  if (op.op === "dispatch") return "token rows cross to their experts' dies";
  if (op.op === "combine") return "expert outputs cross back";
  if (op.op === "gate") return `die ${op.die}: the router gate, ${phase}`;
  return `die ${op.die}: expert ${op.expert} on ${op.rows} rows, ${phase}`;
}

export function MoePanel({
  profile,
  dtype,
  execution,
  doubleBuffer,
  initiallyOpen,
}: {
  profile: GpuProfile;
  dtype: DType;
  execution: Execution;
  doubleBuffer: boolean;
  initiallyOpen: boolean;
}) {
  const level = useLevel();
  const [open, setOpen] = useState(initiallyOpen);
  const [tokens, setTokens] = useState(8);
  const [params, setParams] = useState<MoeParams>(DEFAULTS);
  const [data, setData] = useState<MoeResponse | null>(null);
  const [cursor, setCursor] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const timer = useRef<number | null>(null);

  useEffect(() => {
    if (!open || !profile.link) return;
    let live = true;
    setPlaying(false);
    fetchMoe(
      profile,
      { kind: "matmul", N: tokens, dtype, seed: 0, tileSize: 4, doubleBuffer, steps: 1, execution },
      params,
    )
      .then((r) => {
        if (!live) return;
        setData(r);
        setCursor(0);
        setError(null);
      })
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [open, profile, dtype, execution, doubleBuffer, tokens, params, level]);

  const length = data?.trace.length ?? 0;
  useEffect(() => {
    if (!playing) return;
    timer.current = window.setInterval(() => {
      setCursor((c) => {
        if (c >= length - 1) {
          setPlaying(false);
          return c;
        }
        return c + 1;
      });
    }, 120);
    return () => {
      if (timer.current !== null) clearInterval(timer.current);
    };
  }, [playing, length]);

  if (!profile.link) return null;
  const set = (patch: Partial<MoeParams>) => setParams((p) => ({ ...p, ...patch }));

  const toggle = (
    <label className="moe-open">
      <input type="checkbox" checked={open} onChange={(e) => setOpen(e.target.checked)} />{" "}
      Show a mixture-of-experts layer on two dies
    </label>
  );
  if (!open || !data) {
    return (
      <div className="an-panel moe-panel">
        <h2>Mixture of experts</h2>
        {toggle}
        {open && <p className="mini">{error ?? "Computing the layer…"}</p>}
      </div>
    );
  }

  const { info, trace } = data;
  const state = trace[Math.min(cursor, trace.length - 1)];
  const op = info.timeline.find((o) => cursor >= o.firstState && cursor <= o.lastState);
  const scaleMax = Math.max(info.capacity ?? 0, ...info.expertRows.map((e) => e.routed), 1);
  const bx = (rows: number) => (BAR_W * rows) / scaleMax;
  const busiest = Math.max(...info.dieCycles, 1);
  const mostRows = Math.max(...info.expertRows.map((e) => e.rowsRun), 1);

  return (
    <div
      className="an-panel moe-panel"
      data-dropped={info.dropped}
      data-step-cycles={info.stepCycles}
    >
      <h2>Mixture of experts</h2>
      {toggle}
      {error && <p className="mini">{error}</p>}
      <div className="moe-controls">
        <label>
          tokens
          <select value={tokens} onChange={(e) => setTokens(Number(e.target.value))}>
            {[2, 3, 4, 5, 6, 7, 8].map((n) => <option key={n} value={n}>{n}</option>)}
          </select>
        </label>
        <label>
          experts per token
          <select value={params.topK} onChange={(e) => set({ topK: Number(e.target.value) })}>
            <option value={1}>1</option>
            <option value={2}>2</option>
          </select>
        </label>
        <label>
          router skew
          <select className="moe-skew" value={params.skew} onChange={(e) => set({ skew: Number(e.target.value) })}>
            {[0, 0.25, 0.5, 0.7, 1.5].map((s) => (
              <option key={s} value={s}>{s === 0 ? "0 (no bias)" : s}</option>
            ))}
          </select>
        </label>
        <label>
          overflow
          <select className="moe-mode" value={params.mode} onChange={(e) => set({ mode: e.target.value as MoeParams["mode"] })}>
            <option value="padded">padded</option>
            <option value="dropless">dropless</option>
          </select>
        </label>
        <label>
          capacity factor
          <select
            value={params.capacityFactor}
            disabled={params.mode === "dropless"}
            onChange={(e) => set({ capacityFactor: Number(e.target.value) })}
          >
            {[1, 1.25, 1.5, 2].map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </label>
        <label>
          experts placed
          <select className="moe-placement" value={params.placement} onChange={(e) => set({ placement: e.target.value as MoeParams["placement"] })}>
            {PLACEMENTS.map(([v, label]) => <option key={v} value={v}>{label}</option>)}
          </select>
        </label>
      </div>

      <svg
        className="thermal-strip moe-bars"
        viewBox={`0 0 ${W} ${info.experts * 20 + 20}`}
        role="img"
        aria-label={`Tokens per expert: ${info.expertRows.map((e) => `expert ${e.expert} on die ${e.die}, ${e.routed} routed, ${e.dropped} dropped`).join("; ")}${info.capacity != null ? `; capacity ${info.capacity}` : ""}`}
      >
        <rect className="th-bg" x={0} y={0} width={W} height={info.experts * 20 + 20} rx={3} />
        {info.expertRows.map((e, i) => (
          <g key={e.expert}>
            <text className="th-label" x={6} y={i * 20 + 17}>
              E{e.expert} · die {e.die}
            </text>
            <rect className="moe-bar" x={BAR_X} y={i * 20 + 8} width={bx(e.processed)} height={12} />
            <rect className="moe-bar-dropped" x={BAR_X + bx(e.processed)} y={i * 20 + 8} width={bx(e.dropped)} height={12} />
            <text className="th-label" x={W - 4} y={i * 20 + 17} textAnchor="end">
              {e.routed}
            </text>
          </g>
        ))}
        {info.capacity != null && (
          <>
            <rect className="moe-capacity" x={BAR_X + bx(info.capacity) - 1} y={4} width={2} height={info.experts * 20 + 2} />
            <text className="th-label" x={BAR_X + bx(info.capacity)} y={info.experts * 20 + 16} textAnchor="end">
              capacity {info.capacity}
            </text>
          </>
        )}
      </svg>
      <p className="mini">
        Tokens sent to each expert.
        {info.dropped > 0 && " The red end of a bar is dropped."}
      </p>

      <svg
        className="thermal-strip moe-dies"
        viewBox={`0 0 ${W} 58`}
        role="img"
        aria-label={`Expert cycles per die: die 0 ${info.dieCycles[0]}, die 1 ${info.dieCycles[1]}`}
      >
        <rect className="th-bg" x={0} y={0} width={W} height={58} rx={3} />
        {[0, 1].map((die) => {
          let x = BAR_X;
          return (
            <g key={die}>
              <text className="th-label" x={6} y={die * 24 + 20}>die {die}</text>
              {info.expertRows.filter((e) => e.die === die && e.cycles > 0).map((e) => {
                const width = (BAR_W * e.cycles) / busiest;
                const at = x;
                x += width;
                return (
                  <g key={e.expert}>
                    <rect
                      className={`moe-seg${op?.expert === e.expert ? " now" : ""}`}
                      x={at}
                      y={die * 24 + 8}
                      width={Math.max(0, width - 1)}
                      height={18}
                      fillOpacity={0.35 + (0.65 * e.rowsRun) / mostRows}
                    />
                    {width > 18 && (
                      <text className="th-label" x={at + width / 2} y={die * 24 + 20} textAnchor="middle">
                        E{e.expert}
                      </text>
                    )}
                  </g>
                );
              })}
              <text className="th-label" x={W - 4} y={die * 24 + 20} textAnchor="end">
                {info.dieCycles[die]}
              </text>
            </g>
          );
        })}
      </svg>
      <p className="mini">Cycles each die spends on its experts; a brighter block ran more rows.</p>

      <div className="moe-play">
        <button
          onClick={() => {
            if (cursor >= trace.length - 1) setCursor(0);
            setPlaying((p) => !p);
          }}
        >
          {playing ? "Pause" : "Play the layer"}
        </button>
        <button
          className="moe-next"
          onClick={() => {
            setPlaying(false);
            const next = info.timeline.find((o) => o.firstState > cursor && o.lastState >= o.firstState);
            setCursor(next ? next.firstState : cursor >= trace.length - 1 ? 0 : trace.length - 1);
          }}
        >
          Next operation
        </button>
        <input
          type="range"
          min={0}
          max={trace.length - 1}
          value={Math.min(cursor, trace.length - 1)}
          aria-label="Trace position of the mixture-of-experts layer"
          onChange={(e) => {
            setPlaying(false);
            setCursor(Number(e.target.value));
          }}
        />
      </div>
      <p className="mini moe-now">
        {opLabel(op, state.phase)} · {state.macDone.toLocaleString()} of {data.macTotal.toLocaleString()} MACs
      </p>

      <div className="stat moe-tokens">
        <span>token picks computed · dropped</span>
        <span>{info.processed} · {info.dropped} of {info.routed}</span>
      </div>
      {info.capacity != null && (
        <div className="stat">
          <span>empty slots computed</span>
          <span>{info.paddedRows}</span>
        </div>
      )}
      <div className="stat">
        <span>layer, two dies · one die</span>
        <span>{info.stepCycles} · {info.oneDieCycles} cycles</span>
      </div>
      <div className="stat">
        <span>bytes across the link, each way</span>
        <span>{info.transferBytes[0]} B</span>
      </div>
      {info.notes.map((n) => <p className="mini" key={n}>{n}</p>)}

      <h3>64 experts, top 8, 8 GPUs, 32,768 tokens</h3>
      <table className="droop-table moe-table moe-drops">
        <thead>
          <tr>
            <th>skew</th>
            <th>hot</th>
            <th>cf 1</th>
            <th>1.25</th>
            <th>1.5</th>
            <th>2</th>
            <th>cf, 1%</th>
          </tr>
        </thead>
        <tbody>
          {info.scale.map((r) => (
            <tr key={r.skew}>
              <td>{r.skew}</td>
              <td>{r.hottestOverFair.toFixed(2)}×</td>
              <td>{pct(r.dropCf100)}</td>
              <td>{pct(r.dropCf125)}</td>
              <td>{pct(r.dropCf150)}</td>
              <td>{pct(r.dropCf200)}</td>
              <td>{r.cfForOnePercent.toFixed(2)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">
        Tokens dropped when padded, by capacity factor (cf). "Hot" is the hottest
        expert's load over its fair share; "cf, 1%" is the capacity factor that
        drops under 1%.
      </p>
      <table className="droop-table moe-table moe-places">
        <thead>
          <tr>
            <th>skew</th>
            <th>in order</th>
            <th>in turn</th>
            <th>by load</th>
            <th>same, 8 each</th>
          </tr>
        </thead>
        <tbody>
          {info.scale.map((r) => (
            <tr key={r.skew}>
              <td>{r.skew}</td>
              <td>{r.busiestIndex.toFixed(3)}×</td>
              <td>{r.busiestRoundRobin.toFixed(3)}×</td>
              <td>{r.busiestLpt.toFixed(3)}× ({r.maxExpertsOnAGpuLpt})</td>
              <td>{r.busiestLptEqual.toFixed(3)}×</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">
        Dropless: the busiest GPU's load over the mean. "By load" gives the next
        hottest expert to the least loaded GPU and may put
        more than 8 experts on a GPU; the number in brackets is the most any GPU
        holds. With one expert
        per GPU instead, the hottest needs{" "}
        {info.scale.map((r) => r.replicasHottest).join(", ")} copies at these
        four skews.
      </p>
      <p className="mini">
        The skew is a teaching knob, not a measured router. All-to-all traffic
        at these sizes, with an illustrative 7,168-wide bf16 hidden layer, is{" "}
        {(info.scaleAllToAllBytes / 1e9).toFixed(2)} GB per GPU per layer.
      </p>
    </div>
  );
}
