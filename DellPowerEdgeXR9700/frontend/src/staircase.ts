// DCI-236: the chain of temperatures from the weather to the silicon, as steps.
// Pure layout: every temperature is read from the state the engine sent, and
// the axis from the trace, so no temperature is written down here.

import type { PowerOnState, RegionKind } from "./types";

export type StairState = Pick<
  PowerOnState,
  "ambientC" | "sinkC" | "coolantC" | "siliconC" | "limitC" | "headroomC" | "pumpPercent"
>;

export type SegmentId = "outside" | "sun" | "loop" | "plate" | "lump" | "headroom";

export interface Segment {
  id: SegmentId;
  label: string;
  kind: RegionKind;
  // The map regions this step belongs to (hover link).
  regions: string[];
  // Where the step starts, °C, and how far it rises, K. The base segment
  // starts at the axis floor, so its height is drawn, not a rise.
  fromC: number;
  heightK: number;
}

const round1 = (v: number) => Math.round(v * 10) / 10;

/** The axis every step of the trace shares: from the coldest outside air to
 *  just past the limit, or past a replay that runs over it. */
export function axis(trace: StairState[], state: StairState): { minC: number; maxC: number } {
  const all = [...trace, state];
  const minC = Math.min(...all.map((s) => s.ambientC));
  const top = Math.max(...all.flatMap((s) => [s.limitC, s.siliconC]));
  return { minC, maxC: top + (top - minC) * 0.05 };
}

/** °C to a y coordinate in a strip `height` tall, hottest at the top. */
export function scale(minC: number, maxC: number, height: number): (c: number) => number {
  return (c) => ((maxC - c) / (maxC - minC)) * height;
}

/** Outside, sun, loop, plate and headroom; or, with the pump off, one lump
 *  (board, plate and coolant at a single temperature) and headroom. */
export function steps(state: StairState, floorC: number): Segment[] {
  const { ambientC, sinkC, coolantC, siliconC, headroomC } = state;
  const headroom: Segment = {
    id: "headroom",
    label: "Margin",
    kind: "soc",
    regions: ["soc"],
    fromC: siliconC,
    heightK: headroomC,
  };
  if (state.pumpPercent === 0) {
    return [
      {
        id: "lump",
        label: "Board, plate and coolant",
        kind: "coldplate",
        regions: ["coldplate", "soc"],
        fromC: floorC,
        heightK: round1(siliconC - floorC),
      },
      headroom,
    ];
  }
  return [
    {
      id: "outside",
      label: "Outside",
      kind: "ambient",
      regions: ["outside-air"],
      fromC: floorC,
      heightK: round1(ambientC - floorC),
    },
    {
      id: "sun",
      label: "Sun",
      kind: "ambient",
      regions: ["outside-air"],
      fromC: ambientC,
      heightK: round1(sinkC - ambientC),
    },
    {
      id: "loop",
      label: "Loop",
      kind: "exchanger",
      regions: ["exchanger", "pump"],
      fromC: sinkC,
      heightK: round1(coolantC - sinkC),
    },
    {
      id: "plate",
      label: "Plate",
      kind: "coldplate",
      regions: ["coldplate"],
      fromC: coolantC,
      heightK: round1(siliconC - coolantC),
    },
    headroom,
  ];
}
