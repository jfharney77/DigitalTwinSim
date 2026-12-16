import { FAMILY_COLOURS } from "@twinsim/twin-ui";
import type { OpenedBy, PackState, ServerState } from "../types";

// The fleet as server tiles, one per R570 opened so far. Each tile carries a
// bar per resource the engine packs against: cores, memory, double-wide
// accelerator positions and watts. Every number drawn is a field of the
// trace step; nothing here knows a limit of its own.

const LOST = "#e5534b";
const COLS = 2;
const TILE_W = 48;
const TILE_H = 25;
const GAP = 2;
const PAD = 1;

const OPENED: Record<OpenedBy, string> = {
  first: "first server",
  cores: "opened by cores",
  memory: "opened by memory",
  accelerators: "opened by accelerator positions",
  power: "opened by power",
  spare: "spare",
};

interface Bar {
  key: string;
  label: string;
  used: number;
  limit: number;
  unit: string;
  colour: string;
}

function bars(s: ServerState): Bar[] {
  return [
    { key: "cores", label: "cores", used: s.usedCores, limit: s.coreLimit, unit: "", colour: FAMILY_COLOURS.compute.base },
    { key: "memory", label: "memory", used: s.usedMemoryGb, limit: s.memoryLimitGb, unit: " GB", colour: FAMILY_COLOURS.memory.base },
    { key: "accel", label: "cards", used: s.usedAccelerators, limit: s.acceleratorLimit, unit: "", colour: FAMILY_COLOURS.network.base },
    { key: "watts", label: "watts", used: s.usedWatts, limit: s.wattLimit, unit: " W", colour: FAMILY_COLOURS.power.base },
  ];
}

const fmt = (n: number) => n.toLocaleString("en-US");

function describe(state: PackState): string {
  if (state.servers.length === 0) return "No server has been opened yet.";
  const parts = state.servers.map(
    (s) =>
      `Server ${s.index}, ${OPENED[s.openedBy]}, ${s.powered ? "powered" : "no power"}: ` +
      `${s.usedCores} of ${s.coreLimit} cores, ${s.usedMemoryGb} of ${s.memoryLimitGb} GB, ` +
      `${s.usedAccelerators} of ${s.acceleratorLimit} accelerator positions, ` +
      `${s.usedWatts} of ${s.wattLimit} watts.`,
  );
  return `${state.servers.length} R570 servers. ${parts.join(" ")}`;
}

export function RackView({
  state,
  failed = null,
  onFail,
}: {
  state: PackState;
  // The server the reader has failed, if any.
  failed?: number | null;
  // Present when tiles can be clicked to fail a server.
  onFail?: (server: number) => void;
}) {
  const n = state.servers.length;
  const rows = Math.max(1, Math.ceil(n / COLS));
  const W = PAD * 2 + COLS * TILE_W + (COLS - 1) * GAP;
  const H = PAD * 2 + rows * TILE_H + (rows - 1) * GAP;
  const trackX = 9.5;
  const trackW = 20;

  return (
    <svg
      className="rack-view"
      viewBox={`0 0 ${W} ${H}`}
      role={onFail ? "group" : "img"}
      aria-label={describe(state)}
    >
      <rect x={0.2} y={0.2} width={W - 0.4} height={H - 0.4} rx={1} fill="#0d1420" stroke="#1f2935" strokeWidth={0.3} />
      {n === 0 && (
        <text x={W / 2} y={H / 2 + 0.8} textAnchor="middle" fill="#8fa0b5" fontSize={2.4}>
          no server opened yet
        </text>
      )}
      {state.servers.map((s, i) => {
        const x = PAD + (i % COLS) * (TILE_W + GAP);
        const y = PAD + Math.floor(i / COLS) * (TILE_H + GAP);
        const isTarget = state.targetServer === s.index;
        return (
          <g
            key={s.index}
            className={onFail ? "rack-tile rack-tile-failable" : "rack-tile"}
            opacity={s.powered && failed !== s.index ? 1 : 0.45}
            {...(onFail && {
              role: "button",
              tabIndex: 0,
              "aria-pressed": failed === s.index,
              "aria-label": `Fail server ${s.index}`,
              onClick: () => onFail(s.index),
              onKeyDown: (e: React.KeyboardEvent) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  onFail(s.index);
                }
              },
            })}
          >
            <rect
              x={x}
              y={y}
              width={TILE_W}
              height={TILE_H}
              rx={0.8}
              fill={s.powered ? "#101a2a" : "#0a0f17"}
              stroke={failed === s.index ? LOST : isTarget ? "var(--accent)" : "#3a4a6b"}
              strokeWidth={failed === s.index || isTarget ? 0.5 : 0.25}
            />
            <text x={x + 1.5} y={y + 3.4} fill="#e6edf5" fontSize={2.3}>
              R570 · {s.index}
            </text>
            <text x={x + TILE_W - 1.5} y={y + 3.4} textAnchor="end" fill="#8fa0b5" fontSize={1.9}>
              {failed === s.index ? "failed" : s.powered ? OPENED[s.openedBy] : "no power"}
            </text>
            {bars(s).map((b, k) => {
              const by = y + 6 + k * 4.6;
              const frac = b.limit > 0 ? Math.min(b.used / b.limit, 1) : 0;
              const full = b.limit > 0 && b.used >= b.limit;
              return (
                <g key={b.key}>
                  <text x={x + 1.5} y={by + 2.3} fill="#8fa0b5" fontSize={1.9}>
                    {b.label}
                  </text>
                  <rect x={x + trackX} y={by} width={trackW} height={3} rx={0.4} fill="#0d1420" stroke={full ? b.colour : "#2a3648"} strokeWidth={full ? 0.35 : 0.2} />
                  <rect x={x + trackX} y={by} width={trackW * frac} height={3} rx={0.4} fill={b.colour} opacity={0.85} />
                  <text x={x + TILE_W - 1.5} y={by + 2.3} textAnchor="end" fill={full ? "#e6edf5" : "#b4c0cf"} fontSize={1.9}>
                    {fmt(b.used)} / {fmt(b.limit)}
                    {b.unit}
                  </text>
                </g>
              );
            })}
          </g>
        );
      })}
    </svg>
  );
}
