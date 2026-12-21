import { useEffect, useState } from "react";
import { fetchCutover } from "../api";
import { STRIP, bands, blocks, describe, fmtMin, fmtSeconds, stripHeight } from "../cutoverStrip";
import type { CutoverResponse } from "../types";

// The switch step's cutovers as waves (DCI-329). Every number is the
// backend's; cutoverStrip.ts only places the blocks.
export function CutoverPanel({ level }: { level: number }) {
  const [data, setData] = useState<CutoverResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [hot, setHot] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    fetchCutover()
      .then((d) => live && (setData(d), setError(null)))
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;

  const { plan } = data;
  const height = stripHeight(plan);
  const lanes = Array.from({ length: plan.lanes }, (_, i) => i + 1);

  return (
    <div className="an-card fy co">
      <h3>{data.title}</h3>
      <p className="wv-explain">{data.explanation}</p>
      <dl className="co-figures">
        <div>
          <dt>Service downtime</dt>
          <dd>{fmtSeconds(data.serviceDowntimeSeconds)}</dd>
          <dd className="mini">read off this schedule</dd>
        </div>
        <div>
          <dt>Planned restarts</dt>
          <dd>{fmtSeconds(data.plannedRestartSeconds)}</dd>
          <dd className="mini">
            {data.singletons} single machines, not in the counter
          </dd>
        </div>
        <div>
          <dt>All cutovers</dt>
          <dd>{fmtMin(plan.totalMin)}</dd>
          <dd className="mini">
            {plan.waves.length} waves, {plan.lanes} at a time (estimate)
          </dd>
        </div>
      </dl>
      <svg
        className="co-svg"
        viewBox={`0 0 ${STRIP.width} ${height}`}
        role="img"
        aria-label={describe(plan, data.serviceDowntimeSeconds, data.plannedRestartSeconds)}
      >
        <defs>
          <pattern id="co-hatch" width="6" height="6" patternUnits="userSpaceOnUse"
            patternTransform="rotate(45)">
            <line className="co-hatch-line" x1="0" y1="0" x2="0" y2="6" />
          </pattern>
        </defs>
        {bands(plan).map((b) => (
          <g key={b.wave}>
            <rect className={`co-band co-band-${b.wave % 2}`} x={b.x} y={STRIP.top}
              width={b.w} height={plan.lanes * STRIP.row} />
            <text className="co-wave" x={b.x + 4} y={STRIP.top - 8}>{b.title}</text>
          </g>
        ))}
        {lanes.map((lane) => (
          <text key={lane} className="co-lane" x={STRIP.left - 8}
            y={STRIP.top + (lane - 1) * STRIP.row + STRIP.row / 2 + 4} textAnchor="end">
            Lane {lane}
          </text>
        ))}
        {blocks(plan).map((b) => (
          <g
            key={b.slot.vm}
            className={
              "co-block" + (b.single ? " co-single" : "") +
              (hot === b.slot.code ? " co-hot" : "")
            }
            onMouseEnter={() => setHot(b.slot.code)}
            onMouseLeave={() => setHot(null)}
          >
            <title>
              {`${b.slot.service} (${b.slot.vm}): ${fmtMin(b.slot.minutes)}, wave ${b.slot.wave}` +
                (b.single ? ", single instance: a planned restart" : `, one of ${b.slot.instances}`)}
            </title>
            <rect x={b.x} y={b.y} width={b.w} height={b.h} rx="2" />
            {b.single && (
              <rect className="co-hatch" x={b.x} y={b.y} width={b.w} height={b.h} rx="2" />
            )}
            {b.label && (
              <text x={b.x + b.w / 2} y={b.y + b.h / 2 + 4} textAnchor="middle">{b.label}</text>
            )}
          </g>
        ))}
        {plan.waves.map((w, i) => (
          <text key={w.wave} className="co-axis"
            x={STRIP.left + w.endMin * ((STRIP.width - STRIP.left - STRIP.right) / plan.totalMin)}
            y={height - 5} textAnchor={i === plan.waves.length - 1 ? "end" : "middle"}>
            {fmtMin(w.endMin)}
          </text>
        ))}
        <text className="co-axis" x={STRIP.left} y={height - 5}>0</text>
      </svg>
      <p className="mini">
        Each block is one virtual machine, as wide as its cutover takes. The
        name is the service and the instance number. Hatched blocks are
        single machines: nothing covers for them while they restart. Point at
        a block to outline the other instances of its service.
      </p>
      <table className="wv-table co-table">
        <thead>
          <tr>
            <th>Wave</th><th>Machines</th><th>Cutover minutes</th>
            <th>Time on {plan.lanes} lanes</th><th>Cannot be under</th>
          </tr>
        </thead>
        <tbody>
          {plan.waves.map((w) => (
            <tr key={w.wave}>
              <td>{w.wave}</td>
              <td>{w.vms}</td>
              <td>{w.cutoverMinutes}</td>
              <td>{fmtMin(w.makespanMin)}</td>
              <td>{fmtMin(w.lowerBoundMin)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">
        Planned restarts:{" "}
        {data.plannedRestarts
          .map((r) => `${r.service} ${fmtMin(r.minutes)}`)
          .join(", ")}
        . The load balancer is single, so the services behind it wait for it.
      </p>
      <p className="wv-explain">{data.naiveText}</p>
      <p className="mini">{data.scope}</p>
      <ul className="mini">
        {data.assumptions.map((a) => (
          <li key={a.label}>{a.label}: {a.value} (estimate)</li>
        ))}
      </ul>
    </div>
  );
}
