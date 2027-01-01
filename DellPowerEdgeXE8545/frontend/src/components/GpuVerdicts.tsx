import type { RoomState, ServerRegion, Verdict } from "../types";

// Both builds on every GPU block: the four modules are one build or the other,
// so each line says what Dell's table makes of that build in this room. A build
// that is out of support has a stop mark and its limit; the words come with it,
// so the colour is not the only sign.

const OK = "#6fd3a0";
const STOP = "#ff9a6b";

function Line({ v, x, y, w }: { v: Verdict; x: number; y: number; w: number }) {
  const tone = v.inSupport ? OK : STOP;
  return (
    <g className={v.inSupport ? "gpu-verdict" : "gpu-verdict gpu-refused"}>
      {!v.inSupport && <rect x={x + 0.7} y={y - 1.65} width={w - 1.4} height={3.1} rx={0.5} fill="#2a1710" stroke={STOP} strokeWidth={0.2} />}
      <g transform={`translate(${x + 2.2} ${y - 0.1})`} fill="none" stroke={tone} strokeWidth={0.32}>
        <circle r={0.85} />
        {v.inSupport ? <path d="M-0.42 0.02 L-0.1 0.36 L0.45 -0.32" /> : <path d="M-0.6 -0.6 L0.6 0.6" />}
      </g>
      <text x={x + 3.8} y={y + 0.4} fontSize={1.35} fill={v.inSupport ? "#dbe4f0" : STOP}>
        {v.gpuMemoryGb / 4} GB{v.inSupport ? ", to " : ": limit "}{v.ceilingC.toLocaleString("en-US")} °C
      </text>
    </g>
  );
}

export function GpuVerdicts({
  regions,
  margin,
  state,
  look,
}: {
  regions: ServerRegion[];
  margin: number;
  state: RoomState;
  look?: (id: string) => { opacity: number; dx: number; dy: number };
}) {
  return (
    <g pointerEvents="none" aria-hidden="true">
      {regions.filter((r) => r.kind === "gpu").map((r) => {
        const l = look?.(r.id);
        return (
          <g key={r.id} style={l ? { opacity: l.opacity, transform: `translate(${l.dx}px, ${l.dy}px)` } : undefined}>
            <Line v={state.forty} x={r.x + margin} y={r.y + margin + 5.4} w={r.w} />
            <Line v={state.eighty} x={r.x + margin} y={r.y + margin + 9.2} w={r.w} />
          </g>
        );
      })}
    </g>
  );
}

/** The same in words, for the map's accessible name. */
export function verdictWords(state: RoomState): string {
  return [state.forty, state.eighty]
    .map((v) => `${v.gpuMemoryGb / 4} GB GPUs ${v.inSupport ? "in support" : "out of support"}, limit ${v.ceilingC} °C`)
    .join("; ");
}
