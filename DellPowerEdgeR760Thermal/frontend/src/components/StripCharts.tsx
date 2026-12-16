import type { SimState } from "../types";

// Strip charts on a shared time axis (spec §7): total power, CPU temp,
// and fan rpm from the start of the run to the cursor, so a before/after
// comparison across a timed event stays on the chart. Pure SVG, no chart
// library.

const WINDOW_S = 1800; // longer than any guided scenario

function Path({
  points,
  yMin,
  yMax,
  color,
  w,
  h,
}: {
  points: [number, number][];
  yMin: number;
  yMax: number;
  color: string;
  w: number;
  h: number;
}) {
  if (points.length < 2) return null;
  const x0 = points[0][0];
  const xSpan = Math.max(points[points.length - 1][0] - x0, 1);
  const d = points
    .map(([x, y], i) => {
      const px = ((x - x0) / xSpan) * w;
      const py = h - ((y - yMin) / (yMax - yMin)) * h;
      return `${i === 0 ? "M" : "L"}${px.toFixed(1)},${Math.max(0, Math.min(h, py)).toFixed(1)}`;
    })
    .join(" ");
  return <path d={d} fill="none" stroke={color} strokeWidth={1.2} />;
}

// Horizontal stretches of the cap; a tick with no cap lifts the pen.
function capPath(
  cap: [number, number | null][],
  x0: number,
  x1: number,
  yMin: number,
  yMax: number,
  w: number,
  h: number,
): string {
  const span = Math.max(x1 - x0, 1);
  let pen = false;
  return cap
    .map(([x, y]) => {
      if (y == null) {
        pen = false;
        return "";
      }
      const py = h - ((y - yMin) / (yMax - yMin)) * h;
      const cmd = `${pen ? "L" : "M"}${(((x - x0) / span) * w).toFixed(1)},${py.toFixed(1)}`;
      pen = true;
      return cmd;
    })
    .join(" ");
}

function Chart({
  title,
  unit,
  points,
  color,
  yMin,
  yMax,
  current,
  cap,
}: {
  title: string;
  unit: string;
  points: [number, number][];
  color: string;
  yMin: number;
  yMax: number;
  current: string;
  // A second, dashed line: the power cap in force (TI-104). Gaps where none.
  cap?: [number, number | null][];
}) {
  const W = 260;
  const H = 46;
  return (
    <div className="strip-chart">
      <div className="mini strip-title">
        <span>{title}</span>
        <span style={{ color }}>{current} {unit}</span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none">
        <rect x={0} y={0} width={W} height={H} fill="#0d1420" stroke="#1f2935" strokeWidth={0.5} />
        <Path points={points} yMin={yMin} yMax={yMax} color={color} w={W} h={H} />
        {cap && points.length > 1 && (
          <path
            className="cap-line"
            d={capPath(cap, points[0][0], points[points.length - 1][0], yMin, yMax, W, H)}
            fill="none" stroke="#c8281e" strokeWidth={1} strokeDasharray="4 3"
          />
        )}
      </svg>
    </div>
  );
}

export function StripCharts({
  trace,
  cursor,
}: {
  trace: SimState[];
  cursor: number;
}) {
  const upto = trace.slice(0, cursor + 1);
  const from = Math.max(0, upto.length - WINDOW_S);
  const win = upto.slice(from);
  const power: [number, number][] = win.map((s) => [s.t, s.acPowerW]);
  const temp: [number, number][] = win.map((s) => [s.t, s.cpuTempC]);
  const rpm: [number, number][] = win.map((s) => [s.t, s.fanRpmPct]);
  const cur = win[win.length - 1];
  // Wall power autoscales to the run so a change of a few percent is a
  // visible step, not a flat line; the range is printed in the title.
  const caps: [number, number | null][] = win.map((s) => [s.t, s.powerCapW ?? null]);
  const capped = caps.some(([, y]) => y != null);
  const ys = [...power.map(([, y]) => y), ...caps.map(([, y]) => y ?? 0)].filter((y) => y > 0);
  const lo = ys.length ? Math.min(...ys) : 0;
  const hi = ys.length ? Math.max(...ys) : 200;
  const pad = Math.max(10, (hi - lo) * 0.1);
  const pMin = Math.max(0, Math.floor((lo - pad) / 10) * 10);
  const pMax = Math.ceil((hi + pad) / 10) * 10;

  return (
    <div className="an-panel">
      <h2>Strip charts — shared time axis</h2>
      <Chart
        title={`wall power (axis ${pMin}–${pMax} W${capped ? "; dashed: cap" : ""})`} unit="W" points={power} color="#e8c33d"
        cap={capped ? caps : undefined}
        yMin={pMin} yMax={pMax}
        current={cur ? cur.acPowerW.toFixed(0) : "—"}
      />
      <Chart
        title="CPU temp" unit="°C" points={temp} color="#e07b28"
        yMin={20} yMax={110}
        current={cur ? cur.cpuTempC.toFixed(1) : "—"}
      />
      <Chart
        title="fan rpm" unit="%" points={rpm} color="#2596be"
        yMin={0} yMax={100}
        current={cur ? cur.fanRpmPct.toFixed(0) : "—"}
      />
      <div className="mini">
        From t+{win.length ? win[0].t : 0}s to the cursor. The wall-power axis
        zooms to the run, so read its range in the title. Watch the order
        after any change: power first (instant), temperature second (thermal
        mass), fans third (the controller follows the sensors).
      </div>
    </div>
  );
}
