import { useEffect, useState } from "react";
import { fetchCollective } from "../api";
import {
  barWidth,
  bytesLabel,
  gainLabel,
  names,
  slotsUsed,
  timeLabel,
} from "../collective";
import { useLevel } from "../level";
import type {
  CollectiveCost,
  CollectiveResponse,
  SharpAllocation,
} from "../types";

// When SHARP pays, and which jobs get a tree (DCI-358). Every number comes
// from backend/app/collective.py; the buttons only pick a job size.

const BASIS: Record<string, string> = {
  sourced: "published",
  assumption: "assumed",
  estimate: "estimate",
};
const SCALE_MAX = 18; // the largest gain drawn is 17.7 times
const MIB = 1024 ** 2;

function GainBars({ p, rows }: { p: number; rows: CollectiveCost[] }) {
  const LEFT = 86;
  const WIDTH = 400;
  const ROW = 26;
  const TOP = 30;
  const two = LEFT + barWidth(2, SCALE_MAX, WIDTH);
  const height = TOP + rows.length * ROW + 8;
  const first = rows[0];
  const last = rows[rows.length - 1];
  return (
    <svg
      className="coll-bars"
      viewBox={`0 0 620 ${height}`}
      role="img"
      aria-label={`How many times faster SHARP is than the best the endpoints can do, for ${p.toLocaleString()} endpoints, by message size: ${gainLabel(first.speedup)} at ${bytesLabel(first.bytes)}, falling to ${gainLabel(last.speedup)} at ${bytesLabel(last.bytes)}. A line marks 2 times.`}
    >
      <text x={LEFT} y={14}>
        Message size and how many times faster SHARP is (estimates)
      </text>
      <line className="coll-two" x1={two} x2={two} y1={TOP - 6} y2={height - 4} />
      {rows.map((r, i) => {
        const y = TOP + i * ROW;
        const w = barWidth(r.speedup, SCALE_MAX, WIDTH);
        return (
          <g key={r.bytes} data-gain-row="">
            <text x={LEFT - 8} y={y + 15} textAnchor="end">
              {bytesLabel(r.bytes)}
            </text>
            <rect className="coll-bar" x={LEFT} y={y + 3} width={w} height={16} />
            <text x={LEFT + w + 8} y={y + 15}>
              {gainLabel(r.speedup)}
              {r.overSatMax ? " (two messages)" : ""}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

function Footprints({ a }: { a: SharpAllocation }) {
  const switches = Object.keys(a.capacity);
  const CELL = 64;
  const LEFT = 60;
  const TOP = 44;
  const ROW = 30;
  const used = slotsUsed(a.jobs, a.chosen);
  const width = LEFT + switches.length * CELL + 8;
  const height = TOP + a.jobs.length * ROW + 30;
  return (
    <svg
      className="coll-slots"
      viewBox={`0 0 ${width} ${height}`}
      style={{ maxWidth: width }}
      role="img"
      aria-label={`Which switches each job needs a tree on. ${a.jobs
        .map((j) => `Job ${j.id} needs ${names(j.footprint)}`)
        .join(". ")}. The best choice gives trees to ${names(a.chosen)}.`}
    >
      {switches.map((s, i) => (
        <g key={s}>
          <text x={LEFT + i * CELL + CELL / 2} y={14} textAnchor="middle">
            {s}
          </text>
          <text
            className="coll-dim"
            x={LEFT + i * CELL + CELL / 2}
            y={32}
            textAnchor="middle"
          >
            holds {a.capacity[s]}
          </text>
          <text
            className="coll-dim"
            x={LEFT + i * CELL + CELL / 2}
            y={height - 6}
            textAnchor="middle"
          >
            {used[s] ?? 0} used
          </text>
        </g>
      ))}
      {a.jobs.map((j, r) => {
        const picked = a.chosen.includes(j.id);
        return (
          <g key={j.id} data-job={j.id} data-picked={picked ? "yes" : "no"}>
            <text x={0} y={TOP + r * ROW + 17}>
              Job {j.id}
            </text>
            {switches.map((s, i) =>
              j.footprint.includes(s) ? (
                <rect
                  key={s}
                  className={picked ? "coll-slot coll-slot-picked" : "coll-slot"}
                  x={LEFT + i * CELL + 8}
                  y={TOP + r * ROW + 4}
                  width={CELL - 16}
                  height={ROW - 10}
                />
              ) : null,
            )}
          </g>
        );
      })}
    </svg>
  );
}

function Allocation({ a }: { a: SharpAllocation }) {
  return (
    <div className="an-card uc-build" data-allocation={a.id}>
      <h3>{a.title}</h3>
      <Footprints a={a} />
      <p className="mini">
        Filled boxes are the best choice. A job needs a free tree on every
        switch in its row.
      </p>
      <table>
        <thead>
          <tr>
            <th>Job</th>
            <th>Endpoints</th>
            <th>All-reduces a step</th>
            <th>A tree saves, per step</th>
            <th>Per switch slot</th>
          </tr>
        </thead>
        <tbody>
          {a.jobs.map((j) => (
            <tr key={j.id}>
              <td>{j.id}</td>
              <td>{j.endpoints}</td>
              <td>
                {j.perStep} of {bytesLabel(j.bucketBytes)}
              </td>
              <td>{j.savingMsPerStep.toFixed(2)} ms</td>
              <td>{j.savingPerSlotMs.toFixed(2)} ms</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="stat">
        <span>Biggest saving first</span>
        <span>
          {names(a.greedyChosen)}, {a.greedySavedMs.toFixed(2)} ms
        </span>
      </div>
      <div className="stat">
        <span>Most saving per slot first</span>
        <span>
          {names(a.ratioChosen)}, {a.ratioSavedMs.toFixed(2)} ms
        </span>
      </div>
      <div className="stat">
        <span>Best, by trying every choice</span>
        <span data-allocation-best="">
          {names(a.chosen)}, {a.savedMsPerStep.toFixed(2)} ms
        </span>
      </div>
      <p data-allocation-summary="">{a.summary}</p>
    </div>
  );
}

export function CollectivePage() {
  const level = useLevel();
  const [data, setData] = useState<CollectiveResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [p, setP] = useState(512);

  useEffect(() => {
    let live = true;
    fetchCollective()
      .then((d) => live && (setData(d), setError(null)))
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [level]);

  const sweep = data?.sweeps.find((s) => s.p === p) ?? null;
  const limit = data?.limits.find((l) => l.p === p) ?? null;
  const small = sweep?.rows.find((r) => r.bytes === 64 * 1024) ?? null;
  const large = sweep?.rows.find((r) => r.bytes === 64 * MIB) ?? null;
  const fit = data?.trace.fits.find(
    (f) => f.p === data.trace.endpoints && f.against === "ring",
  );

  const ringFits = (data?.trace.fits ?? [])
    .filter((f) => f.against === "ring")
    .map((f) => f.p);

  return (
    <>
      <div className="an-hero">
        <h2>When SHARP pays, and who gets it</h2>
        {data && <p>{data.note}</p>}
      </div>
      <div className="stage">
        {error && <div className="mini an-error">{error}</div>}
        {data && sweep && (
          <div className="an-card" data-collective-panel="">
            <div className="btnrow" role="group" aria-label="Endpoints in the job">
              {data.sweeps.map((s) => (
                <button
                  key={s.p}
                  className={s.p === p ? "primary" : ""}
                  aria-pressed={s.p === p}
                  onClick={() => setP(s.p)}
                >
                  {s.p.toLocaleString()} endpoints
                </button>
              ))}
            </div>
            <GainBars p={p} rows={sweep.rows} />
            {small && large && (
              <p data-collective-verdict="">
                With {p.toLocaleString()} endpoints, a tree makes a{" "}
                {bytesLabel(small.bytes)} all-reduce {gainLabel(small.speedup)}{" "}
                faster and a {bytesLabel(large.bytes)} one{" "}
                {gainLabel(large.speedup)} faster. The line marks 2 times, which
                is where every job ends up as the message grows.
              </p>
            )}
          </div>
        )}
        {data && sweep && (
          <div className="an-card uc-build">
            <h3>One all-reduce among {p.toLocaleString()} endpoints, three ways</h3>
            <table>
              <thead>
                <tr>
                  <th>Message</th>
                  <th>Ring</th>
                  <th>Halving-doubling</th>
                  <th>SHARP</th>
                  <th>SHARP rate, one port</th>
                </tr>
              </thead>
              <tbody>
                {sweep.rows.map((r) => (
                  <tr key={r.bytes}>
                    <td>{bytesLabel(r.bytes)}</td>
                    <td>{timeLabel(r.ringUs)}</td>
                    <td>{r.rhdUs === null ? "not a power of two" : timeLabel(r.rhdUs)}</td>
                    <td>{timeLabel(r.sharpUs)}</td>
                    <td>{r.sharpGbps.toLocaleString()} Gb/s</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="mini">
              Times are estimates. 1 GiB is 32 bytes over the largest single
              streaming message NVIDIA documents, so it would go as two.
            </p>
          </div>
        )}
        {data && data.allocations.map((a) => <Allocation key={a.id} a={a} />)}
        {data && <p className="mini">{data.capacityNote}</p>}
      </div>
      <aside className="controls">
        {limit && (
          <section className="an-panel">
            <h2>At {p.toLocaleString()} endpoints</h2>
            <div className="stat">
              <span>Switches a message crosses</span>
              <span>{limit.hops}</span>
            </div>
            <div className="stat">
              <span>Levels in the SHARP tree</span>
              <span>{limit.treeDepth}</span>
            </div>
            <div className="stat">
              <span>Gain for very large messages</span>
              <span>{limit.limitRatio.toFixed(2)} times</span>
            </div>
            <div className="stat">
              <span>Ring is half waiting at</span>
              <span>{bytesLabel(limit.ringHalfBytes)}</span>
            </div>
            {limit.rhdHalfBytes !== null && (
              <div className="stat">
                <span>Halving-doubling is half waiting at</span>
                <span>{bytesLabel(limit.rhdHalfBytes)}</span>
              </div>
            )}
            <div className="stat">
              <span>SHARP is half waiting at</span>
              <span>{bytesLabel(limit.sharpHalfBytes)}</span>
            </div>
          </section>
        )}
        {data && fit && (
          <section className="an-panel" data-trace-reading="">
            <h2>The fabric page's two numbers</h2>
            <div className="stat">
              <span>Typed in the trace</span>
              <span>
                {data.trace.hostGbps.toLocaleString()} to{" "}
                {data.trace.sharpGbps.toLocaleString()} Gb/s
              </span>
            </div>
            <div className="stat">
              <span>Their ratio</span>
              <span>{data.trace.ratio}</span>
            </div>
            <div className="stat">
              <span>This model, {data.trace.endpoints} endpoints, {bytesLabel(data.trace.bucketBytes)}, {data.trace.rails} ports</span>
              <span>
                {data.trace.modelHostGbps.toLocaleString()} to{" "}
                {data.trace.modelSharpGbps.toLocaleString()} Gb/s
              </span>
            </div>
            <p className="mini">
              The model gives that ratio against a ring only for{" "}
              {Math.min(...ringFits)} to {Math.max(...ringFits)} endpoints: at{" "}
              {fit.p}, with {bytesLabel(fit.bytes)} messages.
              One 800 Gb/s port cannot reach either number, so they must be a
              sum over about {fit.ports} ports. We read them as a small job
              with large messages on a node with {data.trace.rails} ports.
              That reading is ours; the trace does not say.
            </p>
          </section>
        )}
        {data && (
          <section className="an-panel">
            <h2>What this assumes</h2>
            {data.constants.map((c) => (
              <div className="stat" key={c.label} title={c.note}>
                <span>
                  {c.label} ({BASIS[c.basis]})
                </span>
                <span>
                  {c.value.toLocaleString()} {c.unit}
                </span>
              </div>
            ))}
            <p className="mini">
              No published latency for the switch or the adapter was found, so
              every time on this page is an estimate. The gains for large
              messages do not depend on them.
            </p>
          </section>
        )}
      </aside>
    </>
  );
}
