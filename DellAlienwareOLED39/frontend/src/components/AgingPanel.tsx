import { useEffect, useState } from "react";
import { fetchAging } from "../api";
import { useLevel } from "../level";
import type { AgingResponse } from "../types";
import { HeadroomPip } from "./MonitorView";

// DCI-143: years of a static HUD. Every number is read from GET /api/aging.
// A slider walks the years-of-hud scenario; the 3 x 4 grid shows each zone's
// compensation headroom (the gauge) and, once that is gone, its deficit.

function grid(ids: string[]): { id: string; r: number; c: number }[] {
  return ids.map((id) => {
    const m = id.match(/^px-r(\d+)c(\d+)$/);
    return { id, r: m ? Number(m[1]) - 1 : 0, c: m ? Number(m[2]) - 1 : 0 };
  });
}

function fmtH(h: number): string {
  return h.toLocaleString("en-US");
}

export function AgingPanel() {
  const level = useLevel();
  const [data, setData] = useState<AgingResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [i, setI] = useState(0);
  useEffect(() => {
    fetchAging()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);
  if (error) return <div className="an-panel mini">Aging model unavailable: {error}</div>;
  if (!data) return null;
  const s = data.steps[Math.min(i, data.steps.length - 1)];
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
      <label className="aging-slider mini">
        <input
          type="range"
          min={0}
          max={data.steps.length - 1}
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
      <p className="mini">Left out: {data.leftOut.join(" ")}</p>
    </div>
  );
}
