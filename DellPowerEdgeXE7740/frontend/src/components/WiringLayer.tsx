import type { ServerRegion } from "../types";

// One colour per processor, on the dark diagram (diagrams stay dark).
export const PROCESSOR_COLOR = ["#4fc3f7", "#ffb74d"] as const;
const PATH_COLOR = "#ffffff";

// Where the trunks run, in the anatomy's own coordinates: processor 0 below
// the cage, processor 1 above it and down the right edge. Stylized like the
// rest of the map; no cable route is taken from Dell.
const Y0 = 40.5;
const Y1_TOP = 11.75;
const Y1_CPU = 19.25;
const X1_GAP = 32;
const X1_EDGE = 100.8;

const cx = (r: ServerRegion) => r.x + r.w / 2;

// The line from one slot (or slot block) to its processor.
function route(r: ServerRegion, cpu: ServerRegion): [number, number][] {
  if (r.processor === 0) {
    return [
      [cx(r), r.y < Y0 ? r.y + r.h : r.y],
      [cx(r), Y0],
      [cx(cpu), Y0],
      [cx(cpu), cpu.y + cpu.h],
    ];
  }
  const toCpu: [number, number][] = [
    [X1_GAP, Y1_TOP],
    [X1_GAP, Y1_CPU],
    [cx(cpu), Y1_CPU],
    [cx(cpu), cpu.y],
  ];
  // A rear slot block is below the cage: up the right edge to the trunk.
  return r.y > Y0
    ? [[cx(r), r.y], [cx(r), Y0], [X1_EDGE, Y0], [X1_EDGE, Y1_TOP], ...toCpu]
    : [[cx(r), r.y], [cx(r), Y1_TOP], ...toCpu];
}

// One trunk per processor, the link between the two, and the lit path of
// each picked card. No PCIe switch and no NVLink bridge is drawn.
export function WiringLayer({
  regions,
  pair,
  margin,
}: {
  regions: ServerRegion[];
  pair: string[];
  margin: number;
}) {
  const cpus = [0, 1].map((p) => regions.find((r) => r.id === `cpu-${p}`));
  const [cpu0, cpu1] = cpus;
  if (!cpu0 || !cpu1) return null;
  const slots = regions.filter(
    (r) => r.processor != null && (r.kind === "gpu" || r.kind === "network"),
  );
  const points = (r: ServerRegion) =>
    route(r, cpus[r.processor!]!)
      .map(([x, y]) => `${x},${y}`)
      .join(" ");
  const picked = slots.filter((r) => pair.includes(r.id));
  const crosses = picked.length === 2 && picked[0].processor !== picked[1].processor;
  const linkY = cpu0.y + cpu0.h - 4;
  return (
    <g
      className="wiring-layer"
      transform={`translate(${margin} ${margin})`}
      fill="none"
      pointerEvents="none"
      aria-hidden="true"
    >
      {slots.map((r) => (
        <polyline
          key={r.id}
          points={points(r)}
          stroke={PROCESSOR_COLOR[r.processor!]}
          strokeWidth={0.3}
        />
      ))}
      <line
        className="wiring-link"
        x1={cpu0.x + cpu0.w - 1}
        y1={linkY}
        x2={cpu1.x + 1}
        y2={linkY}
        stroke={crosses ? PATH_COLOR : "#9fb0c6"}
        strokeWidth={crosses ? 1.4 : 0.9}
      />
      {picked.map((r) => (
        <polyline
          key={r.id}
          className="wiring-path"
          points={points(r)}
          stroke={PATH_COLOR}
          strokeWidth={0.6}
        />
      ))}
    </g>
  );
}
