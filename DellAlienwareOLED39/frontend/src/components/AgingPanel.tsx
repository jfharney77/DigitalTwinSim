import { useEffect, useState } from "react";
import { fetchAging } from "../api";
import { useLevel } from "../level";
import type { AgingCurvePoint, AgingResponse } from "../types";
import { HeadroomPip } from "./MonitorView";

// DCI-143: years of a static HUD. Every number is read from GET /api/aging.
// A slider walks the years-of-hud scenario; the 3 x 4 grid shows each zone's
// compensation headroom (the gauge) and, once that is gone, its deficit.
// TI-008: a toggle walks the power-strip scenario instead (the power cut after
// each session) and draws the HUD zone's deficit both ways on one time axis.

function grid(ids: string[]): { id: string; r: number; c: number }[] {
  return ids.map((id) => {
    const m = id.match(/^px-r(\d+)c(\d+)$/);
    return { id, r: m ? Number(m[1]) - 1 : 0, c: m ? Number(m[2]) - 1 : 0 };
  });
}

function fmtH(h: number): string {
  return h.toLocaleString("en-US");
}

const PW = 280;
const PH = 150;
const LEFT = 30;
const RIGHT = 8;
const TOP = 8;
const BOTTOM = 26;

function PowerCurve({
  curve,
  threshold,
  at,
}: {
  curve: AgingCurvePoint[];
  threshold: number;
  at: { years: number; deficit: number };
}) {
  const maxYears = curve[curve.length - 1].years;
  const maxDeficit = Math.ceil(Math.max(...curve.map((p) => p.deficitUncompensated)) * 20) / 20;
  const x = (years: number) => LEFT + (years / maxYears) * (PW - LEFT - RIGHT);
  const y = (d: number) => PH - BOTTOM - (d / maxDeficit) * (PH - TOP - BOTTOM);
  const line = (key: "deficitCompensated" | "deficitUncompensated") =>
    curve.map((p) => `${x(p.years).toFixed(1)},${y(p[key]).toFixed(1)}`).join(" ");
  const yTicks = [0, maxDeficit / 3, (2 * maxDeficit) / 3, maxDeficit];
  return (
    <svg
      className="aging-curve"
      viewBox={`0 0 ${PW} ${PH}`}
      role="img"
      aria-label={`HUD zone luminance deficit over ${maxYears} years. With the power cut after each session it rises from the first month; with compensation running it stays at zero for about nine years.`}
    >
      {yTicks.map((t) => (
        <text key={t} x={LEFT - 4} y={y(t) + 3} textAnchor="end">
          {Math.round(t * 100)}%
        </text>
      ))}
      {[0, 4, 8, 12].map((t) => (
        <text key={t} x={x(t)} y={PH - 14} textAnchor="middle">
          {t}
        </text>
      ))}
      <text x={(LEFT + PW - RIGHT) / 2} y={PH - 3} textAnchor="middle">
        years, four hours a day
      </text>
      <path className="aging-axis" d={`M${LEFT} ${TOP}V${y(0)}H${PW - RIGHT}`} />
      <path className="aging-threshold" d={`M${LEFT} ${y(threshold)}H${PW - RIGHT}`} />
      <text x={x(9)} y={y(threshold) - 3} textAnchor="middle">
        visible at {Math.round(threshold * 100)}%
      </text>
      <polyline className="aging-line-on" points={line("deficitCompensated")} />
      <polyline className="aging-line-off" points={line("deficitUncompensated")} />
      <text x={x(5)} y={y(maxDeficit * 0.78)} textAnchor="middle">
        power cut: no compensation
      </text>
      <text x={x(5)} y={y(0) - 4} textAnchor="middle">
        compensation runs
      </text>
      <circle className="aging-cursor" cx={x(at.years)} cy={y(at.deficit)} r={3} />
    </svg>
  );
}

export function AgingPanel() {
  const level = useLevel();
  const [data, setData] = useState<AgingResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [i, setI] = useState(0);
  const [cut, setCut] = useState(false);
  useEffect(() => {
    fetchAging()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);
  if (error) return <div className="an-panel mini">Aging model unavailable: {error}</div>;
  if (!data) return null;
  const strip = data.powerStrip;
  const steps = cut ? strip.steps : data.steps;
  const s = steps[Math.min(i, steps.length - 1)];
  const zones = grid(Object.keys(s.zoneHeadroomLeft));
  const CW = 14;
  const CH = 9;
  const hud = s.zoneHeadroomLeft[data.hudZone];
  return (
    <div className="an-panel aging-panel">
      <h2>{data.title}</h2>
      <p className="mini">
        The session's HUD picture ({data.hudNits} nits on the HUD, {data.sceneNits} around it),{" "}
        {data.hoursPerDay} hours a day, at {data.panelC} °C. Every constant is an estimate.
      </p>
      <label className="aging-power mini">
        <input
          type="checkbox"
          checked={cut}
          onChange={(e) => {
            setCut(e.target.checked);
            setI(0);
          }}
          aria-label="Power cut after each session"
        />
        Power cut after each session
      </label>
      {cut && <h3 className="aging-strip-title">{strip.title}</h3>}
      <label className="aging-slider mini">
        <input
          type="range"
          min={0}
          max={steps.length - 1}
          value={i}
          onChange={(e) => setI(Number(e.target.value))}
          aria-label="Years of play"
        />
      </label>
      <div className="aging-step">{s.label}</div>
      <svg
        className="aging-grid"
        viewBox={`0 0 ${4 * CW} ${3 * CH}`}
        role="img"
        aria-label={`Compensation headroom left per zone at ${s.years} years; the HUD zone has ${Math.round(hud * 100)}% left`}
      >
        {zones.map((z) => {
          const left = s.zoneHeadroomLeft[z.id];
          const deficit = s.zoneDeficit[z.id];
          return (
            <g key={z.id}>
              <rect
                x={z.c * CW + 0.3}
                y={z.r * CH + 0.3}
                width={CW - 0.6}
                height={CH - 0.6}
                fill={z.id === data.hudZone ? "#2a3547" : "#1a2433"}
                stroke={deficit >= 0.02 ? "#c8281e" : "#2b3a4f"}
                strokeWidth={deficit >= 0.02 ? 0.6 : 0.2}
              />
              <HeadroomPip x={z.c * CW + CW - 2.4} y={z.r * CH + 1} h={CH - 2} left={left} />
            </g>
          );
        })}
      </svg>
      <div className="stat">
        <span>HUD zone headroom left</span>
        <span className="aging-hud-left">{Math.round(hud * 100)}%</span>
      </div>
      <div className="stat">
        <span>HUD zone luminance deficit</span>
        <span>{(s.zoneDeficit[data.hudZone] * 100).toFixed(2)}%</span>
      </div>
      {cut && (
        <>
          <PowerCurve
            curve={strip.curve}
            threshold={strip.visibleDeficit}
            at={{ years: s.years, deficit: s.zoneDeficit[data.hudZone] }}
          />
          <div className="stat">
            <span>outline visible, cycle never runs</span>
            <span>
              {strip.monthsToVisible} months · {strip.monthsToVisibleWithShift} with pixel shift
            </span>
          </div>
          <div className="stat">
            <span>outline visible, cycle runs</span>
            <span>
              {data.hudYearsToVisible} y · {data.hudYearsToVisibleWithShift} y with pixel shift
            </span>
          </div>
          <div className="stat">
            <span>sooner with the power cut</span>
            <span>
              {strip.soonerRatio}× · {strip.soonerRatioWithShift}× with pixel shift
            </span>
          </div>
          <p className="mini">{strip.summary}</p>
          <p className="mini">{strip.dellBehaviour}</p>
        </>
      )}
      {!cut && (
        <>
          <div className="stat">
            <span>compensation limit · visible</span>
            <span>
              {data.hudYearsToLimit} y · {data.hudYearsToVisible} y
            </span>
          </div>
          <div className="stat">
            <span>linear ledger says</span>
            <span>{data.linearHudYears} y</span>
          </div>
          <div className="stat">
            <span>HUD ages faster than the scene by</span>
            <span>
              {data.hudSceneRatio}× (ledger {data.linearHudSceneRatio}×)
            </span>
          </div>
          <div className="stat">
            <span>scene zones' limit</span>
            <span>{data.sceneYearsToLimit} y</span>
          </div>
          <div className="stat">
            <span>visible with pixel shift</span>
            <span>{data.hudYearsToVisibleWithShift} y</span>
          </div>
          <div className="stat">
            <span>5 °C warmer · tandem two-stack</span>
            <span>
              ×{data.warmLifeFactor} life · ×{data.tandemFactor} life
            </span>
          </div>
          <table className="aging-table mini">
            <thead>
              <tr>
                <th>nits held</th>
                <th>ledger h</th>
                <th>n 1.5</th>
                <th>n 1.7</th>
                <th>n 1.9</th>
              </tr>
            </thead>
            <tbody>
              {data.lifeTable.map((r) => (
                <tr key={r.nits}>
                  <td>{fmtH(r.nits)}</td>
                  <td>{fmtH(r.linearHours)}</td>
                  <td>{fmtH(r.hoursN15)}</td>
                  <td>{fmtH(r.hoursN17)}</td>
                  <td>{fmtH(r.hoursN19)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mini">{data.summary}</p>
        </>
      )}
      <p className="mini">Left out: {data.leftOut.join(" ")}</p>
    </div>
  );
}
