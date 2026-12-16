import type { MachineMotion } from "../types";

// Speed against time since the fault, drawn inside the box (x, y, w, h) of an
// SVG: flat until the drive acts, then whatever the mass does. The dashed
// upright marks torque removal.
export function speedPath(m: MachineMotion, x: number, y: number, w: number, h: number) {
  const end = m.standstillMs * 1.08 || 1;
  const top = Math.max(1, ...m.curve.map((p) => p.speedMmS));
  const px = (ms: number) => x + (ms / end) * w;
  const py = (v: number) => y + h - (v / top) * h;
  return {
    px,
    py,
    points: [...m.curve, { ms: end, speedMmS: 0 }]
      .map((p) => `${px(p.ms)},${py(p.speedMmS)}`)
      .join(" "),
  };
}
