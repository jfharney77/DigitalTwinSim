import { useEffect, useState } from "react";
import { fetchLevers } from "../api";
import type { BuildRequest, LeverCurve, LeverHold, LeversResponse } from "../types";

const DEFAULT_WATTS = 500;

// TI-096: what buys the closet time. Every number and curve sample comes from
// /api/levers; this component only draws them.
export function LeversPanel({ build, level }: { build: BuildRequest | null; level: number }) {
  const [watts, setWatts] = useState(DEFAULT_WATTS);
  const [ua, setUa] = useState<number | null>(null); // null: the walls alone
  const [data, setData] = useState<LeversResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const key = build ? JSON.stringify(build) : "";

  useEffect(() => {
    let live = true;
    // A short wait so that dragging a slider asks once.
    const t = window.setTimeout(() => {
      fetchLevers(build, watts, ua)
        .then((d) => {
          if (!live) return;
          setData(d);
          setError(null);
        })
        .catch((e) => live && setError(String(e)));
    }, 120);
    return () => {
      live = false;
      window.clearTimeout(t);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, watts, ua, level]);

  if (error) return <section className="an-card levers-card mini an-error">{error}</section>;
  if (!data) return null;
  const walls = data.wallsUaWPerK;
  const conductance = ua ?? walls;

  return (
    <section className="an-card levers-card">
      <h3 className="grid-title">What buys this closet time</h3>
      <p className="levers-text">{data.lead}</p>
      {data.refused ? (
        <p className="levers-text">This build is refused, so there is no ride-through to lengthen.</p>
      ) : (
        <>
          <div className="levers-sliders">
            <label className="field">
              Watts left running, server included: {watts} W
              <input
                type="range"
                min={100}
                max={500}
                step={5}
                value={watts}
                onChange={(e) => setWatts(Number(e.target.value))}
              />
            </label>
            <label className="field">
              Heat the room loses: {conductance} W/K
              {conductance === walls ? " (walls alone, door shut)" : " (door or fan)"}
              <input
                type="range"
                min={walls}
                max={120}
                step={1}
                value={conductance}
                onChange={(e) => setUa(Number(e.target.value))}
              />
            </label>
          </div>

          {data.curve && <Curve curve={data.curve} holds={data.holds} />}

          <div className="levers-scroll">
            <table className="levers-table">
              <thead>
                <tr>
                  <th>Lever</th>
                  <th>Ceiling</th>
                  <th>Time until the closet passes it</th>
                </tr>
              </thead>
              <tbody>
                {data.rows.map((r) => (
                  <tr key={r.id} data-lever={r.id} className={data.bestIds.includes(r.id) ? "levers-best" : ""}>
                    <th scope="row">{r.label}</th>
                    <td>{`${r.classId}, ${r.limitC.toFixed(1)} °C`}</td>
                    <td>
                      {r.hours === null ? "never passes it" : `${r.hours.toFixed(2)} h`}
                      {data.bestIds.includes(r.id) ? " · buys the most" : ""}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {data.swaps.length > 0 && <p className="mini">Parts swapped means {data.swaps.join(", ")}.</p>}

          <ul className="levers-holds">
            {data.holds.map((h) => (
              <li key={h.classId}>{holdText(h, data.itWatts)}</li>
            ))}
            {data.matchUaWPerK !== null && (
              <li>
                Ventilation alone, at full load, only matches the part swap at {data.matchUaWPerK.toFixed(1)} W/K
                (about {data.matchAirflowLPerS?.toFixed(0)} L/s). Below that, the swap buys more time.
              </li>
            )}
          </ul>
          <p className="levers-text">{data.buildingNote}</p>
          <p className="levers-text">{data.securityNote}</p>
          <p className="mini">{data.nodeNote}</p>
          <p className="mini">{data.estimateNote}</p>
        </>
      )}
    </section>
  );
}

function holdText(h: LeverHold, watts: number): string {
  const head = `To never pass ${h.limitC.toFixed(1)} °C with ${watts} W running`;
  if (h.uaWPerK === null) return `${head}: ${h.message}.`;
  if (h.message) return `${head}: ${h.message}.`;
  return (
    `${head}: ${h.uaWPerK.toFixed(1)} W/K, about ${h.airflowLPerS!.toFixed(0)} L/s ` +
    `(${h.airflowCfm!.toFixed(1)} CFM) of building air through the closet.`
  );
}

const W = 640;
const H = 240;
const LEFT = 58; // room for the larger tick labels on a phone
const RIGHT = 12;
const TOP = 12;
const BOTTOM = 28;

function Curve({ curve, holds }: { curve: LeverCurve; holds: LeverHold[] }) {
  const all = [...curve.asBuiltC, ...curve.yoursC, ...holds.map((h) => h.limitC)];
  const lo = 20;
  const hi = Math.ceil((Math.max(...all) + 2) / 10) * 10;
  const end = curve.hours[curve.hours.length - 1];
  const x = (h: number) => LEFT + (h / end) * (W - LEFT - RIGHT);
  const y = (c: number) => TOP + ((hi - c) / (hi - lo)) * (H - TOP - BOTTOM);
  const path = (temps: number[]) =>
    temps.map((c, i) => `${i ? "L" : "M"}${x(curve.hours[i]).toFixed(1)},${y(c).toFixed(1)}`).join("");
  const yTicks: number[] = [];
  for (let c = lo; c <= hi; c += 10) yTicks.push(c);

  return (
    <figure className="levers-figure">
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={
          `Closet temperature over ${end} hours. As built it reaches ${curve.asBuiltC[curve.asBuiltC.length - 1]} °C; ` +
          `with your settings ${curve.yoursC[curve.yoursC.length - 1]} °C.`
        }
      >
        {yTicks.map((c) => (
          <text key={c} x={LEFT - 6} y={y(c) + 3} textAnchor="end" className="levers-tick">
            {c} °C
          </text>
        ))}
        {[0, 2, 4, 6, 8].map((h) => (
          <text key={h} x={x(h)} y={H - 8} textAnchor={h === 8 ? "end" : "middle"} className="levers-tick">
            {h} h
          </text>
        ))}
        {holds.map((h) => (
          <g key={h.classId}>
            <path d={`M${LEFT},${y(h.limitC)}H${W - RIGHT}`} className="levers-ceiling" />
            <text x={LEFT + 6} y={y(h.limitC) - 4} className="levers-tick">
              {h.classId} ceiling {h.limitC.toFixed(1)} °C
            </text>
          </g>
        ))}
        <path d={path(curve.yoursC)} className="levers-line levers-yours" />
        <path d={path(curve.asBuiltC)} className="levers-line levers-built" />
      </svg>
      <figcaption className="mini">
        Solid: your two sliders. Dashed: as built, door shut at full load. Dotted: each ceiling.
      </figcaption>
    </figure>
  );
}
