// DCI-238: NVIDIA's reason for liquid, held against a micro-ring lock model.
// Everything drawn comes from GET /api/ring-lock (backend/app/ringlock.py);
// the only state here is which of the three rings is shown.
import { useEffect, useState } from "react";
import { fetchRingLock } from "../api";
import { useLevel } from "../level";
import {
  DB_MAX, K_MAX, dbY, kelvinX, lossPath, shareText, shareWidth,
} from "../ringChart";
import type { Box } from "../ringChart";
import type { RingLockResponse } from "../types";

// Read against the chart's own dark panel, like the map's marks.
const PANEL = "#0d1420";
const GRID = "#2a3442";
const NOTE = "#a4a9af";
const LIQUID = "#7cc4ff";
const AIR = "#e0bf5a";
const LIMIT = "#ffffff";
const PLAIN = "#a99bff";

const BW = 640;
const BAR_X = 150;
const BAR_W = 300;
const ROW = 62;
const CW = 640;
const CH = 270;
const CURVE: Box = { x: 58, y: 18, w: 560, h: 190 };

const n = (x: number) => (Math.abs(x) >= 100 ? x.toFixed(0) : String(x));

export function RingLockPanel() {
  const [data, setData] = useState<RingLockResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [ring, setRing] = useState("lateral");
  const level = useLevel();

  useEffect(() => {
    fetchRingLock().then(setData).catch((e) => setError(String(e)));
  }, [level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;
  const c = data.cases.find((x) => x.id === ring) ?? data.cases[0];
  const limitX = BAR_X + shareWidth(BAR_W, 1);
  const barSummary = c.mechanisms
    .map(
      (m) =>
        `${m.label}: liquid ${shareText(m.liquidShare)}, air ${shareText(m.airShare)}.`,
    )
    .join(" ");

  return (
    <section className="resiliency-panel ring-panel">
      <h3>{data.title}</h3>
      <p className="uc-para">{data.summary}</p>
      <p className="mini ring-basis">{data.basis}</p>
      <div className="btnrow" role="group" aria-label="Ring design">
        {data.cases.map((x) => (
          <button
            key={x.id}
            className={x.id === c.id ? "primary" : undefined}
            aria-pressed={x.id === c.id}
            onClick={() => setRing(x.id)}
          >
            {x.label}
          </button>
        ))}
      </div>
      <p className="mini ring-note">{c.note}</p>

      <svg
        className="resiliency-chart ring-bars"
        viewBox={`0 0 ${BW} ${c.mechanisms.length * ROW + 40}`}
        role="img"
        aria-label={`Three candidate reasons for liquid, each as a share of its own limit. ${barSummary}`}
      >
        <rect width={BW} height={c.mechanisms.length * ROW + 40} rx={6} fill={PANEL} />
        {c.mechanisms.map((m, i) => {
          const y = 32 + i * ROW;
          return (
            <g key={m.id} className={`ring-bar-${m.id}`}>
              <text x={14} y={y + 18} fontSize={13} fontWeight={600} fill={LIMIT}>
                {m.label}
              </text>
              {(
                [
                  ["liquid", m.liquid, m.liquidShare, LIQUID, 0],
                  ["air", m.air, m.airShare, AIR, 22],
                ] as const
              ).map(([who, v, share, colour, dy]) => (
                <g key={who}>
                  <rect x={BAR_X} y={y + dy} width={shareWidth(BAR_W, share)} height={16} fill={colour} />
                  <text
                    x={BAR_X + Math.max(shareWidth(BAR_W, share), share > 0.75 ? limitX - BAR_X : 0) + 8}
                    y={y + dy + 12.5}
                    fontSize={12}
                    fill={colour}
                  >
                    {who} {n(v)} of {n(m.limit)} {m.unit}
                  </text>
                </g>
              ))}
            </g>
          );
        })}
        <rect x={limitX - 0.75} y={24} width={1.5} height={c.mechanisms.length * ROW + 4} fill={LIMIT} />
        <text x={limitX} y={17} textAnchor="middle" fontSize={12} fill={LIMIT}>
          each one's limit
        </text>
      </svg>
      <ul className="resiliency-list ring-bases">
        {c.mechanisms.map((m) => (
          <li key={m.id}>
            {m.label}, against {m.limitLabel}. {m.basis}
          </li>
        ))}
      </ul>
      <p className="uc-para ring-verdict">{data.verdict}</p>

      <h3>If the lock stopped: what drift costs one ring</h3>
      <svg
        className="resiliency-chart ring-curve"
        viewBox={`0 0 ${CW} ${CH}`}
        role="img"
        aria-label={
          `Modulation lost against temperature drift for a ring with no lock. ` +
          `Cooling by ${c.flipK} K inverts its bits; with no self-heating, ${c.flipKUnheated} K would. ` +
          `Warming only weakens the signal.`
        }
      >
        <rect width={CW} height={CH} rx={6} fill={PANEL} />
        {[0, 2, 4, DB_MAX].map((d) => (
          <g key={d}>
            <rect x={CURVE.x} y={dbY(CURVE, d) - 0.5} width={CURVE.w} height={1} fill={GRID} />
            <text x={CURVE.x - 8} y={dbY(CURVE, d) + 4} textAnchor="end" fontSize={12} fill={NOTE}>
              {d} dB
            </text>
          </g>
        ))}
        {[-K_MAX, -8, 0, 8, K_MAX].map((k) => (
          <text key={k} x={kelvinX(CURVE, k)} y={CURVE.y + CURVE.h + 18} textAnchor="middle" fontSize={12} fill={NOTE}>
            {k > 0 ? `+${k}` : k}
          </text>
        ))}
        <text x={CURVE.x + CURVE.w / 2} y={CH - 12} textAnchor="middle" fontSize={12} fill={NOTE}>
          kelvins of drift: cooling, then warming
        </text>
        <path d={lossPath(CURVE, c.curve, "unheated")} fill="none" stroke={PLAIN} strokeWidth={2} strokeDasharray="6 4" />
        <path d={lossPath(CURVE, c.curve, "heated")} fill="none" stroke={LIQUID} strokeWidth={2.5} />
      </svg>
      <p className="mini">
        Solid: the ring at its working light. Dashed: the same ring with almost
        no light, so nothing steadies it
        {c.flipK === c.flipKUnheated ? " (the two are one line for this ring)" : ""}. Each
        line ends on the left where the notch's slope changes sign and the bits
        invert: {c.flipK} K of cooling solid, {c.flipKUnheated} K dashed.
      </p>

      <h3>The light's own heating</h3>
      <p className="uc-para">
        A ring nearer the laser absorbs more light and warms, which pushes it
        back. At its bias this ring moves {c.stiffness === 1 ? "freely" : `1 pm for every ${c.stiffness} pm it is pushed`}.
        On the other side of the laser the same effect runs away above about{" "}
        {c.redSideLimitMw} mW. The table is the default ring in the air build.
      </p>
      <div className="ring-scroll">
        <table className="resiliency-table ring-light">
          <thead>
            <tr>
              <th>Light at the ring</th>
              <th>Cooling to the flip</th>
              <th>0.5 dB, cooling</th>
              <th>0.5 dB, warming</th>
              <th>Out of heater</th>
              <th>Over 1 dB</th>
              <th>Inverted</th>
            </tr>
          </thead>
          <tbody>
            {data.powerRows.map((r) => (
              <tr key={r.busMw}>
                <td className="resiliency-num">{r.busMw} mW</td>
                <td className="resiliency-num">{r.flipK} K</td>
                <td className="resiliency-num">{r.toleranceCoolingK} K</td>
                <td className="resiliency-num">{r.toleranceWarmingK} K</td>
                <td className="resiliency-num">{r.airOutOfRange}</td>
                <td className="resiliency-num">{r.airFaded}</td>
                <td className="resiliency-num">{r.airFlipped}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h3>Does the answer hold for other rings?</h3>
      <div className="ring-scroll">
        <table className="resiliency-table ring-sweep">
          <thead>
            <tr>
              <th>Q</th>
              <th>Drift</th>
              <th>Cooling to the flip, no light</th>
              <th>Loop needed at worst</th>
              <th>Heater reach</th>
              <th>Liquid band</th>
              <th>Air band</th>
            </tr>
          </thead>
          <tbody>
            {data.sweep.map((r) => (
              <tr key={`${r.q}-${r.driftPmPerK}`}>
                <td className="resiliency-num">{r.q.toLocaleString("en-US")}</td>
                <td className="resiliency-num">{r.driftPmPerK} pm/K</td>
                <td className="resiliency-num">{r.flipKUnheated} K</td>
                <td className="resiliency-num">{r.loopHzNeeded} Hz</td>
                <td className="resiliency-num">{r.reachK} K</td>
                <td className="resiliency-num">{shareText(r.liquidReachShare)}</td>
                <td className="resiliency-num">{shareText(r.airReachShare)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mini">
        Default heater throughout. The loop is sized for a{" "}
        {data.worstRampKPerS} K/s ramp, the steepest the package estimates
        allow. Liquid would run out of heater too if its cooler coupled the
        ASIC to the rings at {data.liquidSinkAtReach.toFixed(3)} K/W or more;
        air fits below {data.airSinkAtReach.toFixed(3)} K/W.
      </p>

      <h3>Heater watts for a wider swing</h3>
      <table className="resiliency-table ring-watts">
        <thead>
          <tr>
            <th>To cancel</th>
            <th>One ring</th>
            <th>All {data.lanes}</th>
            <th>Of the {data.budgetWatts} W optics budget</th>
            <th>In the default heater's range</th>
          </tr>
        </thead>
        <tbody>
          {data.heaterRows.map((r) => (
            <tr key={r.label}>
              <td>{r.label}</td>
              <td className="resiliency-num">{r.mwPerRing} mW</td>
              <td className="resiliency-num">{r.wattsAllRings} W</td>
              <td className="resiliency-num">{(r.budgetShare * 100).toFixed(1)}%</td>
              <td>{r.withinRange ? "yes" : "no"}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <h3>What the model assumes</h3>
      <ul className="resiliency-list">
        {data.assumptions.map((a) => (
          <li key={a}>{a}</li>
        ))}
      </ul>
      <details className="ring-constants">
        <summary>Every constant, its range and where it came from</summary>
        <table className="resiliency-table">
          <thead>
            <tr>
              <th>Constant</th>
              <th>Used</th>
              <th>Range</th>
              <th>Source</th>
            </tr>
          </thead>
          <tbody>
            {data.constants.map((k) => (
              <tr key={k.label}>
                <td>{k.label}</td>
                <td className="resiliency-num">
                  {k.value} {k.unit}
                </td>
                <td className="resiliency-num">
                  {k.low} to {k.high}
                </td>
                <td>{k.source}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <ul className="resiliency-list resiliency-sources">
          {data.sources.map((s) => (
            <li key={s.url}>
              <a href={s.url} target="_blank" rel="noreferrer">
                {s.label}
              </a>
              . {s.settles}
            </li>
          ))}
        </ul>
      </details>
    </section>
  );
}
