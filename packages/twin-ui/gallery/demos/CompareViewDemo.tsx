import { useState } from "react";
import { CompareView, DiffOutline, counterfactualActive, diffRegions } from "../../src/components/compare";
import type { CompareRegion } from "../../src/components/compare";

// Two toy maps with the same blocks in the same places and the roles
// swapped, stepped by one cursor that this demo (standing in for App.tsx)
// owns.
const LEFT: CompareRegion[] = [
  { id: "feed", kind: "feed", label: "Feed", x: 4, y: 14, w: 14, h: 10 },
  { id: "new", kind: "busbar", label: "800 V busbar", x: 24, y: 6, w: 6, h: 26 },
  { id: "old", kind: "ghost", label: "54 V busbar, not here", x: 36, y: 6, w: 22, h: 26 },
  { id: "load", kind: "load", label: "GPUs", x: 66, y: 10, w: 28, h: 18 },
];
const RIGHT: CompareRegion[] = LEFT.map((r) =>
  r.id === "new" ? { ...r, kind: "ghost", label: "800 V busbar, not here" }
    : r.id === "old" ? { ...r, kind: "busbar", label: "54 V busbar" } : r,
);
const TRACE: string[][] = [[], ["feed"], ["feed", "new"], ["feed", "new", "load"]];

function ToyMap({ regions, active, diff }: { regions: CompareRegion[]; active: Set<string>; diff: Set<string> }) {
  return (
    <svg viewBox="0 0 100 38" style={{ width: "100%", display: "block" }} role="img" aria-label="A toy map">
      <rect x={0.5} y={0.5} width={99} height={37} rx={1.5} fill="#0d1420" stroke="#1f2935" strokeWidth={0.6} />
      {regions.map((r) => {
        const ghost = r.kind === "ghost";
        const lit = !ghost && active.has(r.id);
        return (
          <g key={r.id} className={lit ? "region-active" : undefined}>
            <rect x={r.x} y={r.y} width={r.w} height={r.h} rx={0.8} fill={lit ? "#1d3a66" : "#12233a"}
              stroke={lit ? "#ffd23f" : "#5a6b82"} strokeWidth={0.3} strokeDasharray={ghost ? "1.2 0.9" : undefined} />
          </g>
        );
      })}
      <DiffOutline regions={regions} ids={diff} />
    </svg>
  );
}

export function CompareViewDemo() {
  const [cursor, setCursor] = useState(2);
  const diff = diffRegions(LEFT, RIGHT);
  return (
    <div>
      <CompareView
        stepIndex={cursor}
        stepCount={TRACE.length}
        left={{ title: "This design", regions: LEFT, map: <ToyMap regions={LEFT} active={new Set(TRACE[cursor])} diff={diff} /> }}
        right={{
          title: "The counterfactual",
          regions: RIGHT,
          map: <ToyMap regions={RIGHT} active={counterfactualActive(TRACE[cursor], { old: ["new"] })} diff={diff} />,
        }}
        note="The right-hand map is the same blocks with the roles swapped."
      />
      <div style={{ display: "flex", gap: 8, marginTop: 8 }}>
        <button onClick={() => setCursor((c) => Math.max(0, c - 1))}>Back</button>
        <button className="primary" onClick={() => setCursor((c) => Math.min(TRACE.length - 1, c + 1))}>Step</button>
      </div>
    </div>
  );
}
