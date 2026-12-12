// DCI-120: the floor plan's geometry and the readout's words, with no React
// and no DOM so `npm test` (node --test) can check them. Every level drawn or
// printed comes from GET /api/listener; nothing here computes acoustics.
import type { ListenerResponse, ListenerStep, RoomModel } from "./types.ts";

// The values the controls offer. frontend/static.json repeats these lists
// exactly: on the hosted build a request outside them has no snapshot.
export const DISTANCES = ["0.5", "1", "1.5", "2", "3", "4"] as const;
export const ROOMS = ["hard", "treated", "free"] as const;
export const TOWER_COUNTS = [1, 2] as const;

// Plan units: 20 per metre. The room is drawn 5 x 4 m whichever room is
// chosen, so the chair does not jump when the walls come and go.
export const SCALE = 20;
export const PLAN_W = 120;
export const PLAN_H = 96;
export const ROOM_X = 10;
export const ROOM_Y = 8;
export const ROOM_LENGTH_M = 5;
export const ROOM_WIDTH_M = 4;
// The tower stands 0.7 m from the left wall, halfway across the room. This
// is a schematic position: the model has no wall positions in it.
export const TOWER_AT_M = { x: 0.7, y: 2.0 };
// T560 footprint, wide x deep, in metres (200 mm wide; the depth is drawn).
export const TOWER_SIZE_M = { w: 0.2, d: 0.66 };

export interface PlanGeom {
  room: { x: number; y: number; w: number; h: number } | null;
  tower: { x: number; y: number };
  chair: { x: number; y: number };
  // One faint ring per whole metre, with where its label goes.
  rings: { metres: number; r: number; lx: number; ly: number }[];
  // The dashed circle where the direct sound equals the room's; null with no room.
  critical: { r: number; metres: number } | null;
  chairBeyondCritical: boolean | null;
  // 0 to 0.2: how strongly the room is tinted for the sound it hands back.
  roomTint: number;
}

const RING_LABEL_ANGLE = (25 * Math.PI) / 180;

export function planGeom(room: RoomModel, distanceM: number): PlanGeom {
  const tower = {
    x: ROOM_X + TOWER_AT_M.x * SCALE,
    y: ROOM_Y + TOWER_AT_M.y * SCALE,
  };
  const rings = [1, 2, 3, 4].map((metres) => {
    const r = metres * SCALE;
    return {
      metres,
      r,
      lx: tower.x + r * Math.cos(RING_LABEL_ANGLE),
      ly: tower.y + r * Math.sin(RING_LABEL_ANGLE),
    };
  });
  const rc = room.criticalDistanceM;
  const constant = room.roomConstantM2;
  return {
    room:
      room.id === "free"
        ? null
        : { x: ROOM_X, y: ROOM_Y, w: ROOM_LENGTH_M * SCALE, h: ROOM_WIDTH_M * SCALE },
    tower,
    chair: { x: tower.x + distanceM * SCALE, y: tower.y },
    rings,
    critical: rc === null ? null : { r: rc * SCALE, metres: rc },
    chairBeyondCritical: rc === null ? null : distanceM > rc,
    roomTint: constant === null ? 0 : Math.min(0.2, 2.5 / constant),
  };
}

export function distanceLabel(d: string): string {
  return `${d} m`;
}

export const ROOM_LABEL: Record<(typeof ROOMS)[number], string> = {
  hard: "Hard office",
  treated: "Treated office",
  free: "No room",
};

export interface Readout {
  hasFigure: boolean;
  // Whole decibels, said as "about": the model is not good to a tenth.
  total: string;
  direct: string;
  room: string;
  dell: string;
  power: string;
  // Which part is the larger one at the chair, as a sentence.
  verdict: string;
}

const db = (v: number) => `${Math.round(v)} dB`;

export function readout(step: ListenerStep | null, room: RoomModel): Readout {
  if (!step || step.soundAtListenerDba === null || step.directDba === null) {
    const why =
      step && step.soundMode === "silent"
        ? "fans stopped"
        : "no Dell figure for this step";
    return {
      hasFigure: false,
      total: why,
      direct: "—",
      room: "—",
      dell: "—",
      power: step && step.soundMode === "silent" ? "fans stopped" : "not published by Dell",
      verdict:
        step && step.soundMode === "silent"
          ? "The tower is unplugged and makes no sound."
          : "Dell prints no sound power for this state, so there is nothing to carry to the chair.",
    };
  }
  const rev = step.reverberantDba;
  let verdict: string;
  if (rev === null) {
    verdict = "With no walls, everything at the chair came straight from the tower.";
  } else if (Math.abs(rev - step.directDba) < 0.5) {
    verdict = "At this distance the room hands back as much as arrives directly.";
  } else if (rev > step.directDba) {
    verdict = "Most of what reaches the chair has been handed back by the room, so moving the chair changes little.";
  } else {
    verdict = "Most of what reaches the chair came straight from the tower, so distance still counts here.";
  }
  return {
    hasFigure: true,
    total: `about ${Math.round(step.soundAtListenerDba)} dB(A)`,
    direct: db(step.directDba),
    room: rev === null ? `none (${room.name.toLowerCase()})` : db(rev),
    dell: step.dellBystanderDba === null ? "—" : `${step.dellBystanderDba} dB(A)`,
    power: step.soundBels === null ? "—" : `${step.soundBels.toFixed(1)} B`,
    verdict,
  };
}

// The comparison table: every room at the engine's fixed distances, for this
// step. The engine did the arithmetic (ListenerStep.tableDba); where the step
// has no Dell figure the table shows each room's offset from sound power.
export function comparison(
  data: ListenerResponse,
  step: ListenerStep | null,
): { room: RoomModel; cells: string[] }[] {
  return data.rooms.map((room, i) => ({
    room,
    cells: room.offsets.map((o, j) => {
      const level = step?.tableDba[i]?.[j];
      return level === undefined
        ? `${signed(o.offsetDb)} dB`
        : `${Math.round(level)} dB(A)`;
    }),
  }));
}

export function signed(v: number): string {
  const r = Math.round(v);
  return r > 0 ? `+${r}` : r < 0 ? `−${Math.abs(r)}` : "0";
}
