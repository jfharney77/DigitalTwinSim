import type { SimState, ViewingResponse } from "../types";
import {
  cellOpacity, nearestProfile, normalEnd, panelPoint, panelPoints, thresholdRun,
} from "../viewingSketch";

// DCI-312: contrast across the width of the curved VA class from where the
// viewer sits, with a flat panel of the same width ghosted beneath, and a
// plan view (to scale) with the seat on it. The angles, edge contrasts and
// shares printed here are the trace's; the bands are the backend's profile
// for the nearest served seat (GET /api/viewing). Nothing is computed here
// but where to draw. The contrast-against-angle law is an estimate and the
// caption says so.

const VB_W = 360;
const BAND_L = 96, BAND_R = 352;
const CURVED_Y = 22, CURVED_H = 14, FLAT_Y = 48, FLAT_H = 10;
const PLAN_TOP = 84, PLAN_MID = 142;
const MM = 0.13;            // plan view: px per millimetre, both axes
const Z0 = 78;              // px of the screen's centre
const VB_H = 222;
const fmt = (n: number) => Math.round(n).toLocaleString("en-US");
const pct = (v: number) => `${Math.round(v * 100)}%`;

export function ViewingStrip({ data, state }: {
  data: ViewingResponse; state: SimState | null;
}) {
  if (!state || state.seatCm == null || state.edgeAngleDeg == null
      || state.edgeContrast == null || state.flatEdgeAngleDeg == null
      || state.flatEdgeContrast == null) return null;
  const seat = state.seatCm;
  const profile = nearestProfile(data.profiles, seat);
  if (!profile) return null;
  const n = profile.curved.length;
  const cw = (BAND_R - BAND_L) / n;
  const native = data.nativeContrast;
  const zx = (z: number) => Z0 + z * MM;
  const xy = (x: number) => PLAN_MID + x * MM;
  const line = (pts: { x: number; z: number }[]) =>
    pts.map((p) => `${zx(p.z).toFixed(1)},${xy(p.x).toFixed(1)}`).join(" ");
  const half = data.widthMm / 2;
  const eye = { x: 0, z: seat * 10 };
  const edges = [panelPoint(-half, data.radiusMm), panelPoint(half, data.radiusMm)];
  const normal = normalEnd(-half, data.radiusMm, 260);
  const band = (values: number[], y: number, h: number, cls: string) => {
    const run = thresholdRun(values, data.threshold);
    return (
      <g className={cls}>
        {values.map((v, i) => (
          <rect key={i} className="viewing-cell" x={BAND_L + i * cw} y={y}
                width={cw + 0.2} height={h} fillOpacity={cellOpacity(v, native)} />
        ))}
        <rect className="viewing-band-frame" x={BAND_L} y={y}
              width={BAND_R - BAND_L} height={h} />
        {run && (
          <line className="viewing-run" x1={BAND_L + run[0] * cw} x2={BAND_L + (run[1] + 1) * cw}
                y1={y + h + 2.5} y2={y + h + 2.5} />
        )}
      </g>
    );
  };
  const exact = profile.seatCm === seat;
  return (
    <figure className="viewing-strip">
      <figcaption>
        <strong>Contrast across the screen from your seat</strong>
        <span className="mini badge-estimate">
          estimate: contrast halves {data.phiHalfDeg}° off the normal (not a Dell figure); the angles are exact
        </span>
      </figcaption>
      <svg viewBox={`0 0 ${VB_W} ${VB_H}`} role="img"
           aria-label={`From ${fmt(seat)} cm, in a dark room: the edge of the curved screen is ${
             state.edgeAngleDeg.toFixed(1)} degrees off its normal and keeps about ${
             fmt(state.edgeContrast)} to 1 of the centre's ${fmt(native)} to 1. A flat panel of the same width would be ${
             state.flatEdgeAngleDeg.toFixed(1)} degrees and about ${fmt(state.flatEdgeContrast)} to 1. Seen from above, the seat is ${
             fmt(seat)} cm from the screen and the centre of the curve is ${fmt(data.radiusMm / 10)} cm away.`}>
        {/* Bands */}
        <text x={BAND_L} y={CURVED_Y - 5}>{fmt(state.edgeContrast)}:1</text>
        <text x={(BAND_L + BAND_R) / 2} y={CURVED_Y - 5} textAnchor="middle">
          centre {fmt(native)}:1 (Dell)
        </text>
        <text x={BAND_R} y={CURVED_Y - 5} textAnchor="end">{fmt(state.edgeContrast)}:1</text>
        <text x={4} y={CURVED_Y + 10}>this screen, {data.radiusMm.toFixed(0)}R</text>
        {band(profile.curved, CURVED_Y, CURVED_H, "viewing-band viewing-curved")}
        <text x={4} y={FLAT_Y + 8}>flat, same width</text>
        {band(profile.flat, FLAT_Y, FLAT_H, "viewing-band viewing-flat")}
        <text x={BAND_L} y={FLAT_Y + FLAT_H + 13}>{fmt(state.flatEdgeContrast)}:1</text>
        <text x={(BAND_L + BAND_R) / 2} y={FLAT_Y + FLAT_H + 13} textAnchor="middle">
          line under a band: {fmt(data.threshold)}:1 or better
        </text>
        <text x={BAND_R} y={FLAT_Y + FLAT_H + 13} textAnchor="end">{fmt(state.flatEdgeContrast)}:1</text>

        {/* Plan view, to scale: screen at the left, viewer to the right */}
        <text x={4} y={PLAN_TOP + 6}>seen from</text>
        <text x={4} y={PLAN_TOP + 16}>above,</text>
        <text x={4} y={PLAN_TOP + 26}>to scale</text>
        <line className="viewing-axis" x1={zx(0)} x2={zx(2000)} y1={PLAN_MID} y2={PLAN_MID} />
        {[50, 100, 150, 200].map((cm) => (
          <g key={cm}>
            <line className="viewing-tick" x1={zx(cm * 10)} x2={zx(cm * 10)}
                  y1={PLAN_MID + 52} y2={PLAN_MID + 56} />
            <text x={zx(cm * 10)} y={PLAN_MID + 66} textAnchor="middle">{cm} cm</text>
          </g>
        ))}
        <polyline className="viewing-flat-panel" points={line(panelPoints(data.widthMm, null, 2))} />
        <polyline className="viewing-ray" points={line([edges[0], eye, edges[1]])} />
        <polyline className="viewing-normal" points={line([edges[0], normal])} />
        <polyline className="viewing-panel" points={line(panelPoints(data.widthMm, data.radiusMm))} />
        <g className="viewing-centre">
          <line x1={zx(data.radiusMm) - 3} x2={zx(data.radiusMm) + 3} y1={PLAN_MID - 3} y2={PLAN_MID + 3} />
          <line x1={zx(data.radiusMm) - 3} x2={zx(data.radiusMm) + 3} y1={PLAN_MID + 3} y2={PLAN_MID - 3} />
        </g>
        <text x={VB_W - 4} y={PLAN_MID - 10} textAnchor="end">
          centre of the curve, {fmt(data.radiusMm / 10)} cm
        </text>
        <circle className="viewing-seat" cx={zx(eye.z)} cy={PLAN_MID} r={4} />
        <text className="viewing-seat-label" x={zx(eye.z)} y={PLAN_MID + 44} textAnchor="middle">
          seat {fmt(seat)} cm
        </text>
      </svg>
      <div className="mini viewing-readout">
        From {fmt(seat)} cm the edge of this screen is {state.edgeAngleDeg.toFixed(1)}° off
        its normal (the dashed line) and keeps about {fmt(state.edgeContrast)}:1.
        A flat panel of the same width would be {state.flatEdgeAngleDeg.toFixed(1)}° and
        about {fmt(state.flatEdgeContrast)}:1.
        {state.shareAbove1500 != null && state.flatShareAbove1500 != null && (
          <> {pct(state.shareAbove1500)} of this screen's width is
          at {fmt(data.threshold)}:1 or better; flat, {pct(state.flatShareAbove1500)}.</>
        )}
        {!exact && <> The bands are drawn for {fmt(profile.seatCm)} cm, the nearest seat served.</>}
      </div>
      <div className="mini">
        Dark-room figures: room light lowers every one of them, edge and centre alike
        (see "Contrast you see"). {data.note}
      </div>
    </figure>
  );
}
