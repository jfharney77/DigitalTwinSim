import type { FeedState, ServerAnatomy } from "../types";

// Drawn over the chassis in the feed-lost scenario: the six supplies as six
// blocks (the three on the lost feed go dark) and each GPU's watts. Positions
// come from the anatomy regions, so a moved region takes its marks with it.

export function FeedOverlay({
  anatomy,
  state,
  offset,
}: {
  anatomy: ServerAnatomy;
  state: FeedState;
  offset: number;
}) {
  const psu = anatomy.regions.find((r) => r.id === "psu-bank");
  const gpus = anatomy.regions.filter((r) => r.kind === "gpu");
  const gap = 0.5;
  const w = psu ? (psu.w - gap * 7) / 6 : 0;
  return (
    <g className="feed-overlay" pointerEvents="none">
      {psu &&
        Array.from({ length: 6 }, (_, i) => {
          const live = i < state.psusLive;
          const x = psu.x + offset + gap + i * (w + gap);
          const y = psu.y + offset + psu.h - 8.5;
          return (
            <g key={i} className={live ? "psu-live" : "psu-dark"}>
              <rect
                x={x}
                y={y}
                width={w}
                height={7}
                rx={0.4}
                fill={live ? "#1f6f4a" : "#05080d"}
                stroke={live ? "#62d6a0" : "#8494aa"}
                strokeWidth={0.25}
                strokeDasharray={live ? undefined : "0.6 0.4"}
              />
              <text x={x + w / 2} y={y + 4.2} textAnchor="middle" fontSize={1.7} fill={live ? "#ffffff" : "#aab6c8"}>
                {i < 3 ? "A" : "B"}
              </text>
            </g>
          );
        })}
      {gpus.map((r) => (
        <g key={r.id}>
          <rect
            x={r.x + offset + 0.6}
            y={r.y + offset + r.h - 4}
            width={r.w - 1.2}
            height={3.2}
            rx={0.4}
            fill="#05080d"
            stroke={state.gpuWattsEach < 1000 ? "#ffd166" : "#8494aa"}
            strokeWidth={0.25}
          />
          <text
            className="gpu-cap"
            x={r.x + offset + r.w / 2}
            y={r.y + offset + r.h - 1.7}
            textAnchor="middle"
            fontSize={1.9}
            fill={state.gpuWattsEach < 1000 ? "#ffd166" : "#ffffff"}
          >
            {state.gpuWattsEach.toLocaleString("en-US")} W
          </text>
        </g>
      ))}
    </g>
  );
}
