import "./flowpath.css";

/**
 * FlowLayer — markers travelling along a twin's power, coolant and data
 * paths (future_enhancements/11).
 *
 * The paths are data: the anatomy's optional `flowPaths` (backend
 * `twinkit.flow.FlowPath`), each a polyline in the anatomy's own units and
 * the name of the trace field that says how much is flowing. This layer
 * reads that field off the current step and turns it into marker speed and
 * spacing, relative to the field's largest value anywhere in the trace. So
 * no rate lives in the frontend, and the motion is comparable only within
 * one path's own run: faster means more, not a measured velocity.
 *
 * A path whose field is zero on this step draws its faint track and no
 * markers at all. Under prefers-reduced-motion the stylesheet removes the
 * moving dashes and shows static arrowheads and the rate instead.
 *
 * Render it inside the map's <svg>, after the regions. `offset` is the
 * margin the map draws around the anatomy; `unit` scales stroke and marker
 * sizes for maps whose coordinate space is not about 100 wide.
 */

export type FlowKind = "coolant" | "power" | "data";

export interface FlowPathData {
  id: string;
  kind: FlowKind;
  label: string;
  /** Polyline in anatomy units, in the direction of travel. */
  points: [number, number][];
  /** The trace field's name in the backend (documentation only here). */
  rateField: string;
  /** The same field as it appears on a trace state. */
  rateKey: string;
  unit: string;
}

/** A trace step, read by field name. */
export type FlowState = object | null | undefined;

export interface FlowReading {
  path: FlowPathData;
  /** The trace value on this step. */
  rate: number;
  /** rate / the largest rate this path reaches in the trace, 0 to 1. */
  level: number;
  text: string;
  /**
   * False for the second and later paths that share a label and a field:
   * they are one flow drawn along several lines, so it is named once.
   */
  first: boolean;
}

function fieldOf(state: FlowState, key: string): number {
  const v = state ? (state as Record<string, unknown>)[key] : 0;
  return typeof v === "number" && Number.isFinite(v) && v > 0 ? v : 0;
}

function formatRate(rate: number, unit: string): string {
  const digits = rate >= 100 ? 0 : rate >= 10 ? 1 : 2;
  return `${rate.toLocaleString("en-US", { maximumFractionDigits: digits })} ${unit}`;
}

/** What each path carries on this step. Shared by the layer and the legend. */
export function readFlows(
  paths: FlowPathData[] | undefined,
  state: FlowState,
  trace: readonly FlowState[],
): FlowReading[] {
  const seen = new Set<string>();
  return (paths ?? []).map((path) => {
    const rate = fieldOf(state, path.rateKey);
    const peak = trace.reduce<number>((m, s) => Math.max(m, fieldOf(s, path.rateKey)), 0);
    const group = `${path.label}\u0000${path.rateKey}`;
    const first = !seen.has(group);
    seen.add(group);
    return {
      path,
      rate,
      level: peak > 0 ? Math.min(1, rate / peak) : 0,
      text: formatRate(rate, path.unit),
      first,
    };
  });
}

function pathD(points: [number, number][], offset: number): string {
  return points
    .map(([x, y], i) => `${i === 0 ? "M" : "L"}${x + offset} ${y + offset}`)
    .join(" ");
}

// Marker motion from the 0-to-1 level. Both are monotonic, so more flow is
// always both faster and denser; the numbers are a drawing choice.
const SLOW = 3; // map units per second at the lowest level
const FAST = 16;
const SPARSE = 9; // map units between markers at the lowest level
const DENSE = 3.5;

export function FlowLayer({
  paths,
  state,
  trace,
  offset = 0,
  unit = 1,
}: {
  paths?: FlowPathData[];
  state: FlowState;
  trace: readonly FlowState[];
  offset?: number;
  unit?: number;
}) {
  const readings = readFlows(paths, state, trace);
  if (readings.length === 0) return null;
  return (
    <g className="flowpath-layer" aria-hidden="true">
      {readings.map(({ path, rate, level, text, first }) => {
        const d = pathD(path.points, offset);
        const flowing = rate > 0;
        const period = (SPARSE - (SPARSE - DENSE) * level) * unit;
        const speed = (SLOW + (FAST - SLOW) * level) * unit;
        // Static arrowheads, one per segment long enough to hold one, and
        // the rate on the longest segment. Shown only under reduced motion.
        const segments = path.points.slice(1).map((b, i) => {
          const a = path.points[i];
          const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
          return { a, b, len };
        });
        const longest = segments.reduce((m, s) => (s.len > m.len ? s : m), segments[0]);
        const size = 1.1 * unit;
        return (
          <g
            key={path.id}
            className={`flowpath flowpath-${path.kind}`}
            data-flow-path={path.id}
            data-flow-level={level.toFixed(3)}
          >
            <path className="flowpath-track" d={d} strokeWidth={0.5 * unit} />
            {flowing && (
              <path
                className="flowpath-markers"
                data-flow-marker={path.id}
                d={d}
                strokeWidth={1.1 * unit}
                strokeDasharray={`0.01 ${period}`}
                style={
                  {
                    "--flow-period": `${period}`,
                    "--flow-duration": `${(period / speed).toFixed(3)}s`,
                  } as React.CSSProperties
                }
              />
            )}
            {flowing && (
              <g className="flowpath-static">
                {segments
                  .filter((s) => s.len >= 4 * unit)
                  .map((s, i) => {
                    const mx = (s.a[0] + s.b[0]) / 2 + offset;
                    const my = (s.a[1] + s.b[1]) / 2 + offset;
                    const deg = (Math.atan2(s.b[1] - s.a[1], s.b[0] - s.a[0]) * 180) / Math.PI;
                    return (
                      <polygon
                        key={i}
                        className="flowpath-arrow"
                        data-flow-arrow={path.id}
                        points={`${-size},${-size * 0.7} ${size},0 ${-size},${size * 0.7}`}
                        transform={`translate(${mx} ${my}) rotate(${deg})`}
                      />
                    );
                  })}
                {first && (
                <text
                  className="flowpath-rate"
                  x={(longest.a[0] + longest.b[0]) / 2 + offset}
                  y={(longest.a[1] + longest.b[1]) / 2 + offset - 1.6 * unit}
                  fontSize={1.7 * unit}
                  strokeWidth={0.5 * unit}
                >
                  {text}
                </text>
                )}
              </g>
            )}
          </g>
        );
      })}
    </g>
  );
}

/**
 * The legend that goes with a FlowLayer: one line per path with what it
 * carries on this step, and the sentence that says what the speed means.
 * It is also the layer's text alternative (the layer is aria-hidden).
 */
export function FlowLegend({
  paths,
  state,
  trace,
}: {
  paths?: FlowPathData[];
  state: FlowState;
  trace: readonly FlowState[];
}) {
  const readings = readFlows(paths, state, trace);
  if (readings.length === 0) return null;
  return (
    <div className="flow-legend" data-flow-legend>
      <ul>
        {readings.filter((r) => r.first).map(({ path, rate, text }) => (
          <li key={path.id} className={`flowpath-${path.kind}`}>
            <i />
            {path.label}: {rate > 0 ? text : "no flow at this step"}
          </li>
        ))}
      </ul>
      <p>
        Markers move along each path while something flows there. Their speed is illustrative:
        faster means more, not a measured velocity.
      </p>
    </div>
  );
}
