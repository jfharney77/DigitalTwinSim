import { useState } from "react";
import { IsoSwitch, IsoView } from "../../src/components/isometric";
import type { IsoMode, IsoRegion } from "../../src/components/isometric";

// A toy chassis: a board on the floor, two parts on it, and a riser above.
// The z and height values are made up for the demo, as they are illustrative
// in the twins.
const REGIONS: (IsoRegion & { kind: string })[] = [
  { id: "bay", kind: "a", label: "Drive bay", x: 2, y: 2, w: 10, h: 40, z: 0, height: 10 },
  { id: "board", kind: "b", label: "System board", x: 16, y: 6, w: 50, h: 32, z: 0, height: 1 },
  { id: "cpu", kind: "c", label: "CPU", x: 24, y: 12, w: 16, h: 14, z: 1, height: 6 },
  { id: "dimm", kind: "c", label: "DIMMs", x: 44, y: 12, w: 16, h: 6, z: 1, height: 4 },
  { id: "riser", kind: "d", label: "Riser", x: 44, y: 24, w: 20, h: 12, z: 6, height: 5 },
  { id: "psu", kind: "a", label: "PSU", x: 72, y: 6, w: 24, h: 14, z: 0, height: 5 },
];
const FILL: Record<string, string> = { a: "#12233a", b: "#1a2433", c: "#2b2412", d: "#16281a" };

export function IsoViewDemo() {
  const [mode, setMode] = useState<IsoMode>("iso");
  const [exploded, setExploded] = useState(false);
  const [selected, setSelected] = useState<string | null>(null);
  return (
    <div style={{ maxWidth: 640 }}>
      <IsoSwitch mode={mode} onMode={setMode} exploded={exploded} onExploded={setExploded} />
      {mode === "iso" ? (
        <IsoView
          width={100}
          height={44}
          regions={REGIONS}
          ariaLabel="A toy chassis, isometric view"
          paint={(r) => ({ fill: FILL[r.kind], stroke: "#5a6b82", text: "#cdd6e3" })}
          selected={selected}
          onSelect={setSelected}
          exploded={exploded}
        />
      ) : (
        <p>The twin's own top-down map draws here.</p>
      )}
    </div>
  );
}
