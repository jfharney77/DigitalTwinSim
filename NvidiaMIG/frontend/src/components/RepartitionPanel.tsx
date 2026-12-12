import { useEffect, useRef, useState } from "react";
import { KIND_STYLE } from "./GpuView";
import type {
  RepartitionOption,
  RepartitionPlacement,
  RepartitionResponse,
} from "../types";
import "../plan.css";

// "Repartition or wait" (DCI-134): the layouts that would shorten instance
// 2's queue on the saturate step, what draining the tenants they touch
// costs, and the answer at the reader's own drain time. Every layout,
// figure and sentence comes from /api/repartition, which carries the answer
// for each drain time the slider offers; this file holds layout only.

// Drawing units, the same as the "Try a layout" lanes above it: one memory
// slice is one CELL wide.
const PAD = 2;
const LABEL_W = 25;
const CELL = 9;
const AXIS_H = 5;
const ROW_H = 10;
const GAP = 1.5;
const MONO = '"SF Mono", ui-monospace, "Cascadia Code", Menlo, monospace';
const ERROR = "#e0685a";
const TXT = "#cdd6e3";
const DIM = "#8fa0b8";
const REBUILT = "#e8eef7";

function isOpenHash(): boolean {
  return /^#repartition$/i.test(window.location.hash);
}

function tenants(list: number[]): string {
  return list.length === 0 ? "none" : list.join(", ");
}

interface LaneRow {
  id: string;
  label: string;
  placements: RepartitionPlacement[];
  evicted: number[];
}

function describeRow(row: LaneRow): string {
  const parts = row.placements.map(
    (p) => `tenant ${p.tenant} in ${p.profile} at position ${p.start}${p.kept ? "" : ", rebuilt"}`,
  );
  const gone = row.evicted.length > 0 ? `; evicted: tenant ${tenants(row.evicted)}` : "";
  return `${row.label}: ${parts.join("; ")}${gone}`;
}

function RepartLanes({ rows, memorySlices }: { rows: LaneRow[]; memorySlices: number }) {
  const width = PAD * 2 + LABEL_W + CELL * memorySlices;
  const rowY = (i: number) => PAD + AXIS_H + i * (ROW_H + GAP);
  const height = rowY(rows.length) + PAD - GAP;
  const x0 = PAD + LABEL_W;
  const cells = Array.from({ length: memorySlices }, (_, i) => i);
  const mem = KIND_STYLE.memory;
  return (
    <svg
      className="plan-lanes repart-lanes"
      viewBox={`0 0 ${width} ${height}`}
      role="img"
      aria-label={rows.map(describeRow).join(". ")}
      style={{ fontFamily: MONO }}
    >
      <rect x={0} y={0} width={width} height={height} rx={1.5} fill="#0d1420" stroke="#1f2935" strokeWidth={0.3} />
      <text x={PAD} y={PAD + 3.4} fill={DIM} fontSize={2.6}>
        memory slice
      </text>
      {cells.map((c) => (
        <text key={c} x={x0 + c * CELL + CELL / 2} y={PAD + 3.4} fill={DIM} fontSize={2.8} textAnchor="middle">
          {c}
        </text>
      ))}
      {rows.map((row, i) => {
        const y = rowY(i);
        return (
          <g key={row.id} className="repart-lane">
            <text x={PAD} y={y + (row.evicted.length > 0 ? 4 : ROW_H / 2 + 1.1)} fill={TXT} fontSize={3}>
              {row.label}
            </text>
            {row.evicted.length > 0 && (
              <text x={PAD} y={y + 8} fill={ERROR} fontSize={2.6}>
                evicts T{row.evicted.join(", T")}
              </text>
            )}
            {cells.map((c) => (
              <rect key={c} x={x0 + c * CELL + 0.3} y={y} width={CELL - 0.6} height={ROW_H} fill="#111a28" stroke="#243246" strokeWidth={0.25} />
            ))}
            {row.placements.map((p) => {
              const w = p.memorySlices * CELL;
              const cx = x0 + p.start * CELL + w / 2;
              const wide = p.memorySlices > 1;
              return (
                <g key={p.tenant} className={p.kept ? "repart-kept" : "repart-rebuilt"}>
                  <rect
                    x={x0 + p.start * CELL + 0.4}
                    y={y + 0.4}
                    width={w - 0.8}
                    height={ROW_H - 0.8}
                    rx={0.6}
                    fill={mem.fill}
                    stroke={p.kept ? mem.stroke : REBUILT}
                    strokeWidth={p.kept ? 0.35 : 0.5}
                    strokeDasharray={p.kept ? undefined : "1.6 1.1"}
                  />
                  <text x={cx} y={y + (wide ? 4.2 : ROW_H / 2 + 1.1)} fill={mem.text} fontSize={3} textAnchor="middle">
                    T{p.tenant}
                  </text>
                  {wide && (
                    <text x={cx} y={y + 7.9} fill={mem.text} fontSize={2.5} textAnchor="middle">
                      {p.profile}
                    </text>
                  )}
                </g>
              );
            })}
          </g>
        );
      })}
    </svg>
  );
}

function OptionRow({ o }: { o: RepartitionOption }) {
  const short = o.placements.filter((p) => o.shrunk.includes(p.tenant) && p.deliveredUnits < p.demandUnits);
  return (
    <tr>
      <th scope="row">{o.id}</th>
      <td>
        {o.layoutText}
        {o.shrunk.length > 0 && (
          <span className="repart-shrunk">
            {" "}
            Shrunk: tenant {tenants(o.shrunk)}
            {short.map((p) => `; tenant ${p.tenant} gets ${p.deliveredUnits} of ${p.demandUnits}`).join("")}.
          </span>
        )}
      </td>
      <td>{tenants(o.drained)}</td>
      <td>{o.deliveredUnits}</td>
      <td>+{o.gainUnits}</td>
      <td>{o.drainLossUnits} × drain time</td>
      <td>{o.breakEvenDrains.toFixed(2)} drain times</td>
      <td>{o.roundTripDrains.toFixed(2)} drain times</td>
    </tr>
  );
}

export function RepartitionPanel({ data }: { data: RepartitionResponse | null }) {
  const [drain, setDrain] = useState<number | null>(null);
  const [wholeGpu, setWholeGpu] = useState(false);
  const [shrink, setShrink] = useState(false);
  const heading = useRef<HTMLHeadingElement | null>(null);
  const section = useRef<HTMLElement | null>(null);

  // #repartition brings the panel into view and moves focus to its heading.
  const arrived = data !== null;
  useEffect(() => {
    if (!arrived) return;
    const go = () => {
      if (!isOpenHash()) return;
      section.current?.scrollIntoView({ block: "start" });
      heading.current?.focus({ preventScroll: true });
    };
    go();
    window.addEventListener("hashchange", go);
    return () => window.removeEventListener("hashchange", go);
  }, [arrived]);

  if (!data) return null;

  const minutes = drain ?? data.drainMinutesDefault;
  const variant =
    data.variants.find((v) => v.scope === (wholeGpu ? "gpu" : "affected") && v.shrink === shrink) ??
    data.variants[0];
  const advice = variant.advice.find((a) => a.drainMinutes === minutes) ?? variant.advice[0];
  const rows: LaneRow[] = [
    { id: "now", label: "Now", placements: data.current, evicted: [] },
    ...variant.options.map((o) => ({
      id: o.id,
      label: `Option ${o.id}`,
      placements: o.placements,
      evicted: o.evicted,
    })),
  ];

  return (
    <section className="an-card plan-panel repart-panel" id="repartition" ref={section} aria-labelledby="repart-title">
      <h3 id="repart-title" className="plan-title" tabIndex={-1} ref={heading}>
        {data.title}
      </h3>
      <p className="plan-intro">{data.intro}</p>

      <div className="plan-builder">
        <div className="plan-group">
          <label className="plan-label" htmlFor="repart-drain">
            Drain time: {minutes} {minutes === 1 ? "minute" : "minutes"} (an estimate)
          </label>
          <input
            id="repart-drain"
            className="repart-slider"
            type="range"
            min={data.drainMinutesMin}
            max={data.drainMinutesMax}
            step={1}
            value={minutes}
            onChange={(e) => setDrain(Number(e.target.value))}
          />
        </div>
        <label className="repart-check">
          <input
            type="checkbox"
            className="repart-scope"
            checked={wholeGpu}
            onChange={(e) => setWholeGpu(e.target.checked)}
          />
          <span>{data.scopeLabel}</span>
        </label>
        <label className="repart-check">
          <input
            type="checkbox"
            className="repart-shrink"
            checked={shrink}
            onChange={(e) => setShrink(e.target.checked)}
          />
          <span>{data.shrinkLabel}</span>
        </label>
      </div>

      <div className="plan-results" aria-live="polite">
        <h4 className="plan-verdict repart-verdict">
          {advice.verdict === "repartition" ? `Repartition to option ${advice.optionId}` : "Wait"}
        </h4>
        <p className="plan-verdict-text repart-advice">{advice.text}</p>
      </div>

      <div className="repart-drawing">
        <RepartLanes rows={rows} memorySlices={data.memorySlices} />
        <p className="plan-caption">
          Columns are memory-slice positions 0 to {data.memorySlices - 1}. T2 is tenant 2. A solid
          block is an instance that is left as it is. A dashed block is destroyed and created
          again, so its tenant stops for one drain time.
          {wholeGpu ? " With the whole GPU drained, the tenants in solid blocks stop as well." : ""}
        </p>
      </div>

      <div className="repart-scroll">
        <table className="plan-table repart-table">
          <caption>
            Demand {data.demandUnits.join(", ")} units per unit time, tenant 1 first; {data.queuedUnits}{" "}
            queued now. Work is in the trace's units.
          </caption>
          <thead>
            <tr>
              <th scope="col">Option</th>
              <th scope="col">New layout</th>
              <th scope="col">Tenants drained</th>
              <th scope="col">Delivered after</th>
              <th scope="col">Gain</th>
              <th scope="col">Drain loss</th>
              <th scope="col">Break-even, one way</th>
              <th scope="col">With the return trip</th>
            </tr>
          </thead>
          <tbody>
            {variant.options.map((o) => (
              <OptionRow key={o.id} o={o} />
            ))}
            <tr>
              <th scope="row">Wait</th>
              <td>unchanged</td>
              <td>none</td>
              <td>{data.deliveredUnits}</td>
              <td>0</td>
              <td>0</td>
              <td>none</td>
              <td>none</td>
            </tr>
          </tbody>
        </table>
      </div>
      {variant.otherOptions > 0 && (
        <p className="plan-caption">
          {variant.otherOptions} more {variant.otherOptions === 1 ? "layout gains" : "layouts gain"}{" "}
          something and {variant.otherOptions === 1 ? "is" : "are"} not listed: each uses the profiles
          of a listed option, or pays for itself later than every option listed.
        </p>
      )}

      <div className="plan-notes">
        <p>
          {data.explain.equation}. {data.explain.explanation}
        </p>
        <p>{data.modelNote}</p>
        <p>{data.drainNote}</p>
        <p>{data.scopeNote}</p>
        <p>{data.shrinkNote}</p>
        <p>{data.placementsNote}</p>
        <p className="plan-sources">
          Sources:{" "}
          {data.sources.map((s, i) => (
            <span key={s.url}>
              {i > 0 ? " · " : ""}
              <a href={s.url} target="_blank" rel="noreferrer">
                {s.label}
              </a>
            </span>
          ))}
        </p>
      </div>
    </section>
  );
}
