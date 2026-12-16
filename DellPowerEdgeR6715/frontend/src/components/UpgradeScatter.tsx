import type { KeyboardEvent } from "react";
import type { UpgradeOption } from "../types";

// Every build that reaches the target: modules bought across, bandwidth
// ceiling up. Builds that land on the same point share one dot; the table
// under the chart lists each of them.

const W = 100;
const H = 56;
const LEFT = 9;
const RIGHT = 4;
const TOP = 5;
const BOTTOM = 9;
const MAX_BOUGHT = 24;
const MAX_GBPS = 550;

const x = (bought: number) => LEFT + (bought / MAX_BOUGHT) * (W - LEFT - RIGHT);
const y = (gbps: number) => H - BOTTOM - (gbps / MAX_GBPS) * (H - TOP - BOTTOM);
const name = (o: UpgradeOption) => `${o.count} × ${o.dimmGb}`;

export function UpgradeScatter({
  options,
  selected,
  startGbps,
  onSelect,
}: {
  options: UpgradeOption[];
  selected: UpgradeOption | null;
  startGbps: number;
  onSelect: (id: string) => void;
}) {
  const points = new Map<string, UpgradeOption[]>();
  for (const o of options) {
    const key = `${o.bought}:${o.bandwidthGbps}`;
    points.set(key, [...(points.get(key) ?? []), o]);
  }
  return (
    <svg
      viewBox={`0 0 ${W} ${H}`}
      className="up-scatter"
      role="group"
      aria-label="Upgrade options: modules bought across, bandwidth ceiling up"
    >
      {[0, 128, 256, 384, 499.2].map((v) => (
        <g key={v}>
          <line x1={LEFT} x2={W - RIGHT} y1={y(v)} y2={y(v)} className="up-grid" />
          <text x={LEFT - 1} y={y(v) + 0.6} textAnchor="end" className="up-tick">
            {v}
          </text>
        </g>
      ))}
      {[0, 4, 8, 12, 16, 20, 24].map((v) => (
        <text key={v} x={x(v)} y={H - BOTTOM + 3.4} textAnchor="middle" className="up-tick">
          {v}
        </text>
      ))}
      <text x={(LEFT + W - RIGHT) / 2} y={H - 1} textAnchor="middle" className="up-axis">
        modules bought
      </text>
      <text x={1} y={2.4} className="up-axis">
        bandwidth ceiling, GB/s (today: {startGbps.toFixed(1)})
      </text>
      <line x1={LEFT} x2={W - RIGHT} y1={y(startGbps)} y2={y(startGbps)} className="up-today" />
      {[...points.entries()].map(([key, group]) => {
        const first = group[0];
        const shown = group.find((o) => o.id === selected?.id) ?? first;
        const isSel = shown.id === selected?.id;
        const label = group.length > 1 ? `${name(shown)} +${group.length - 1}` : name(shown);
        const pick = () => onSelect(first.id);
        // Two points close above one another: the lower one is labelled below.
        const crowded = [...points.values()].some(
          ([o]) =>
            o.bought === first.bought &&
            o.bandwidthGbps > first.bandwidthGbps &&
            o.bandwidthGbps - first.bandwidthGbps < 40,
        );
        return (
          <g
            key={key}
            className="up-point"
            role="button"
            tabIndex={0}
            aria-pressed={isSel}
            aria-label={`${group.map((o) => `${name(o)} GB`).join(", ")}: ${first.bought} bought, ${first.bandwidthGbps} GB/s`}
            onClick={pick}
            onKeyDown={(e: KeyboardEvent) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                pick();
              }
            }}
          >
            <circle cx={x(first.bought)} cy={y(first.bandwidthGbps)} r={isSel ? 1.7 : 1.2} className={isSel ? "up-dot selected" : "up-dot"} />
            <text
              x={x(first.bought)}
              y={y(first.bandwidthGbps) + (crowded ? 3.4 : -2.2)}
              textAnchor={first.bought >= 22 ? "end" : first.bought <= 2 ? "start" : "middle"}
              className="up-label"
            >
              {label}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
