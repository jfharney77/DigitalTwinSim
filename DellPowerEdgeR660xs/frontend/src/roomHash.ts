// #room or #room=<°C>/<metres>: the room grid's two inputs.
export interface Room {
  room: number;
  altitude: number;
}

// The API's defaults, so the first view is a GET the static build snapshots.
export const DEFAULT_ROOM: Room = { room: 35, altitude: 1600 };

export function roomHash(r: Room): string {
  return `room=${r.room}/${r.altitude}`;
}

export function roomFromHash(): Room | null {
  const m = window.location.hash.match(/^#room=(\d+)\/(\d+)$/);
  if (!m) return null;
  const room = Math.min(46, Math.max(15, Number(m[1])));
  const altitude = Math.min(3048, Number(m[2]));
  return { room, altitude };
}
