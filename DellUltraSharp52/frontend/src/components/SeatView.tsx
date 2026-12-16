import { useEffect, useState } from "react";
import { fetchViewing } from "../api";
import type { Layout, MonitorId, RegionView, ViewingResponse } from "../types";

// The panel from the seat: a top view to scale (millimetres are SVG units),
// sight lines to each region's edges, and under it a sample character per
// region at the size it appears next to one at the centre. Every number is
// computed by backend/app/viewing.py; this file only draws.

const EDGE_PAD = 90;

const pct = (v: number) => `${Math.round(v * 100)}%`;

// A character scaled by its apparent width and height, over the outline of the
// same character at the centre.
function Sample({ width, height, label }: { width: number; height: number; label: string }) {
  return (
    <figure className="seat-sample">
      <svg viewBox="-30 -30 60 60" role="img" aria-label={`${label}: ${pct(width)} wide, ${pct(height)} tall`}>
        <text className="seat-ghost" textAnchor="middle" y="18">
          M
        </text>
        <text className="seat-char" textAnchor="middle" y="18" transform={`scale(${width} ${height})`}>
          M
        </text>
      </svg>
      <figcaption>
        {label}
        <br />
        {pct(width)} × {pct(height)}
      </figcaption>
    </figure>
  );
}

export function SeatView({
  monitor,
  layout,
  level,
}: {
  monitor: MonitorId;
  layout: Layout;
  level: number;
}) {
  const [data, setData] = useState<ViewingResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [distance, setDistance] = useState<number | null>(null);
  const [flat, setFlat] = useState(false);

  useEffect(() => {
    let live = true;
    fetchViewing(monitor)
      .then((v) => {
        if (!live) return;
        setData(v);
        setError(null);
      })
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [monitor, level]);

  if (error) return <div className="an-card seat-view mini an-error">{error}</div>;
  if (!data) return null;

  const stops = data.seats.map((s) => s.distanceMm);
  const d = distance ?? data.defaultDistanceMm;
  const seat = data.seats.find((s) => s.distanceMm === d) ?? data.seat;
  const showFlat = flat && seat.flat !== null;
  const screen = showFlat ? seat.flat! : seat.screen;
  const shown = layout === "none" ? "1x1" : layout;
  const regions: RegionView[] = (screen.layouts.find((l) => l.layout === shown) ?? screen.layouts[0]).regions;

  const half = data.widthMm / 2 + EDGE_PAD;
  const depth = stops[stops.length - 1] + EDGE_PAD;
  const line = (points: [number, number][]) => points.map(([x, z]) => `${x},${z}`).join(" ");
  // Sight lines to every region boundary, once each (top and bottom rows share).
  const marks = new Map<string, [number, number]>();
  for (const r of regions) {
    marks.set(`${r.fromXMm}`, [r.fromXMm, r.fromZMm]);
    marks.set(`${r.toXMm}`, [r.toXMm, r.toZMm]);
  }

  return (
    <div className="an-card seat-view">
      <h2>The panel from the seat</h2>
      <p>{data.intro}</p>
      <label className="field">
        Viewing distance: {d} mm{d === data.defaultDistanceMm ? " (estimate)" : ""}
        <input
          type="range"
          min={stops[0]}
          max={stops[stops.length - 1]}
          step={stops[1] - stops[0]}
          value={d}
          onChange={(e) => setDistance(Number(e.target.value))}
        />
      </label>
      {seat.flat !== null && (
        <div className="btnrow" role="group" aria-label="Panel shape">
          <button className={showFlat ? "" : "active"} aria-pressed={!showFlat} onClick={() => setFlat(false)}>
            Curved, as sold
          </button>
          <button className={showFlat ? "active" : ""} aria-pressed={showFlat} onClick={() => setFlat(true)}>
            Flat panel
          </button>
        </div>
      )}
      <svg
        className="seat-top"
        viewBox={`${-half} ${-EDGE_PAD} ${2 * half} ${depth + EDGE_PAD}`}
        role="img"
        aria-label={`Top view to scale: the ${showFlat || screen.radiusMm === null ? "flat" : "curved"} panel, ${Math.round(data.widthMm)} millimetres wide, and an eye ${d} millimetres from its centre. It fills ${Math.round(screen.fieldDeg)} degrees from side to side.`}
      >
        {showFlat && <polyline className="seat-ghostline" points={line(seat.screen.outline)} />}
        {[...marks.values()].map(([x, z]) => (
          <line key={x} className="seat-sight" x1={0} y1={d} x2={x} y2={z} />
        ))}
        <line className="seat-centre" x1={0} y1={d} x2={0} y2={0} />
        <polyline className="seat-panel" points={line(screen.outline)} />
        <circle className="seat-eye" cx={0} cy={d} r={28} />
        <text x={52} y={d + 14}>
          eye
        </text>
        <line className="seat-scale" x1={-half + 40} y1={depth - 40} x2={-half + 540} y2={depth - 40} />
        <text x={-half + 40} y={depth - 66}>
          500 mm
        </text>
      </svg>
      <div className="seat-readout">
        <div className="stat">
          <span>field filled, side to side</span>
          <span>{screen.fieldDeg.toFixed(0)}°</span>
        </div>
        <div className="stat">
          <span>outer edge: off the centre line / from square</span>
          <span>
            {screen.edge.azimuthDeg.toFixed(1)}° / {screen.edge.incidenceDeg.toFixed(1)}°
          </span>
        </div>
        <div className="stat">
          <span>outer edge: distance from the eye</span>
          <span>{Math.round(screen.edge.rangeMm)} mm</span>
        </div>
        <div className="stat">
          <span>a character at the outer edge, width × height</span>
          <span>
            {pct(screen.edge.widthRatio)} × {pct(screen.edge.heightRatio)}
          </span>
        </div>
      </div>
      <div className="seat-regions">
        {regions.map((r) => (
          <div key={r.label} className="seat-region">
            <strong>{r.label}</strong>
            <div className="seat-pair">
              <Sample width={r.meanWidthRatio} height={r.meanHeightRatio} label="average" />
              <Sample width={r.worstWidthRatio} height={r.worstHeightRatio} label="worst edge" />
            </div>
          </div>
        ))}
      </div>
      <p className="mini">
        Width × height of a character, as a share of the same character at the
        centre (the outline). Regions follow the step shown on the desk above.
      </p>
      <p className="mini">{data.shapeNote}</p>
      <p className="mini">{data.assumption}</p>
    </div>
  );
}
