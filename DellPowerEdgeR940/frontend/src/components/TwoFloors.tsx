import type { ChassisAnatomy, PowerOnState } from "../types";
import { KIND_ACTIVE_FILL, KIND_STYLE } from "./ChassisView";

// The R940 cut across, seen from the front. The map above looks down, and from
// there the expansion module can only be drawn beside the first two processors;
// this shows that it lies over them. Positions across the machine are the map's
// own (a region's y and h); how far up a floor is is schematic.

const X0 = 4;
const WIDTH = 92;
const FLOOR = { lower: 30, upper: 17.5 };
const LIFT = 11; // how far up the module waits while it is being lowered
const HEIGHT = { cpu: 7, memory: 5 } as const;

export type Module = "absent" | "lowering" | "in";

/** Where the module is on this step, from the ledger (are its slots counted?)
 * and the power (it goes in with the machine off). */
export function moduleAt(state: PowerOnState, moduleRow: number): Module {
  if (!state.ledger || !(state.ledger.rows[moduleRow]?.value > 0)) return "absent";
  return state.powerWatts === 0 ? "lowering" : "in";
}

export function TwoFloors({ anatomy, state }: { anatomy: ChassisAnatomy; state: PowerOnState }) {
  const where = moduleAt(state, 1);
  const at = (y: number) => X0 + (y / anatomy.height) * WIDTH;
  const floor = (ids: string[], base: number) =>
    anatomy.regions.filter((r) => ids.includes(r.id)).map((r) => {
      const h = r.kind === "cpu" ? HEIGHT.cpu : HEIGHT.memory;
      const lit = state.activeRegions.includes(r.id);
      const w = (r.h / anatomy.height) * WIDTH;
      return (
        <g key={r.id}>
          <rect x={at(r.y)} y={base - h} width={w} height={h} rx={0.6} fill={lit ? KIND_ACTIVE_FILL[r.kind] : KIND_STYLE[r.kind].fill}
                stroke={lit ? "var(--accent)" : KIND_STYLE[r.kind].stroke} strokeWidth={lit ? 0.45 : 0.25} />
          {(r.kind === "cpu" || w > 8) && (
            <text x={at(r.y) + w / 2} y={base - h / 2 + 0.6} textAnchor="middle" fontSize={r.kind === "cpu" ? 1.9 : 1.4} fill={lit ? "#ffffff" : KIND_STYLE[r.kind].text}>
              {r.kind === "cpu" ? r.label : "DIMMs"}
            </text>
          )}
        </g>
      );
    });
  const said = {
    absent: "One floor: nothing above processors 1 and 2",
    lowering: "The second floor comes down over processors 1 and 2",
    in: "Two floors: processors 3 and 4 lie over 1 and 2",
  }[where];
  return (
    <svg className="two-floors" viewBox="0 0 100 40" role="img" aria-label={`The server cut across, seen from the front. ${said}.`} data-module={where}>
      <rect x={0.3} y={0.3} width={99.4} height={39.4} rx={1.5} fill="#0d1420" stroke="#1f2935" strokeWidth={0.4} />
      <text x={X0} y={4} fontSize={1.9} fill="#dbe4f0">{said}</text>
      <rect x={X0 - 1.5} y={8.4} width={WIDTH + 3} height={24.4} rx={0.8} fill="none" stroke="#33425a" strokeWidth={0.35} />
      {floor(["cpu1", "cpu2", "dimm-1a", "dimm-1b", "dimm-2a", "dimm-2b"], FLOOR.lower)}
      <rect x={X0} y={FLOOR.lower} width={WIDTH} height={1} fill="#4f6a52" />
      <text x={X0} y={35.6} fontSize={1.5} fill="#8a9bb2">System board, seen from the front with the server cut across. Heights are schematic.</text>
      {where !== "in" && (
        <g>
          <rect x={X0} y={FLOOR.upper - HEIGHT.cpu} width={WIDTH} height={HEIGHT.cpu + 1} rx={0.6} fill="none" stroke="#727a84" strokeWidth={0.3} strokeDasharray="1.1 0.8" />
          {where === "absent" && <text x={50} y={FLOOR.upper - 2.6} textAnchor="middle" fontSize={1.6} fill="#a9b1bb">empty</text>}
        </g>
      )}
      {where !== "absent" && (
        <g className="floor-module" style={{ transform: `translateY(${where === "lowering" ? -LIFT + 7 : 0}px)` }}>
          {floor(["cpu3", "cpu4", "dimm-3a", "dimm-3b", "dimm-4a", "dimm-4b"], FLOOR.upper)}
          <rect x={X0} y={FLOOR.upper} width={WIDTH} height={1} fill="#4f6a52" />
        </g>
      )}
      {where === "lowering" &&
        [20, 80].map((x) => <path key={x} d={`M${x} 18.4 v3.6 m-1.4 -1.6 l1.4 1.8 l1.4 -1.8`} fill="none" stroke="var(--accent)" strokeWidth={0.5} />)}
    </svg>
  );
}
