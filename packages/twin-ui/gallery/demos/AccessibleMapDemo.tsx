import { useState } from "react";
import { MapFrame, useAccessibleMap } from "../../src/components/a11y";
import { Legend, kindActiveFills, kindStyles } from "../../src/components/legend";
import { usePanZoom } from "../../src/components/panzoom";

// One toy map carrying all three map features: the keyboard and screen-reader
// structure (a11y/), the shared palette and legend (legend/), and the reader's
// camera with its overview (panzoom/). Tab into it; plus and minus zoom.
const KINDS = ["cpu", "memory", "drive", "nic", "psu", "fan", "bmc", "tpm", "board", "ghost"] as const;
type Kind = (typeof KINDS)[number];
const STYLE = kindStyles(KINDS);
const ACTIVE = kindActiveFills(KINDS);
const LABEL: Record<Kind, string> = {
  cpu: "processors", memory: "memory", drive: "drives", nic: "network card", psu: "power supplies",
  fan: "fans", bmc: "management controller", tpm: "security chip", board: "mainboard", ghost: "empty bay",
};
const REGIONS: { id: string; kind: Kind; label: string; x: number; y: number; w: number; h: number }[] = [
  { id: "drive", kind: "drive", label: "Drives", x: 4, y: 4, w: 92, h: 8 },
  { id: "fan", kind: "fan", label: "Fans", x: 4, y: 15, w: 92, h: 6 },
  { id: "cpu1", kind: "cpu", label: "CPU 1", x: 14, y: 25, w: 20, h: 14 },
  { id: "mem", kind: "memory", label: "DIMMs", x: 38, y: 25, w: 24, h: 14 },
  { id: "cpu2", kind: "cpu", label: "CPU 2", x: 66, y: 25, w: 20, h: 14 },
  { id: "psu", kind: "psu", label: "PSUs", x: 4, y: 43, w: 22, h: 10 },
  { id: "bmc", kind: "bmc", label: "BMC", x: 30, y: 43, w: 14, h: 10 },
  { id: "tpm", kind: "tpm", label: "TPM", x: 47, y: 43, w: 10, h: 10 },
  { id: "nic", kind: "nic", label: "NIC", x: 60, y: 43, w: 16, h: 10 },
  { id: "bay", kind: "ghost", label: "Empty", x: 79, y: 43, w: 17, h: 10 },
];
const STEPS: string[][] = [[], ["psu"], ["psu", "bmc"], ["psu", "bmc", "fan"], ["cpu1", "cpu2", "mem"], ["drive", "nic"]];
const BOUNDS = { name: "Toy server", width: 100, height: 57 };

export function AccessibleMapDemo() {
  const [cursor, setCursor] = useState(0);
  const [selected, setSelected] = useState<string | null>(null);
  const active = new Set(STEPS[cursor]);
  const panZoom = usePanZoom({ id: "gallery-toy-server", width: BOUNDS.width, height: BOUNDS.height });
  const map = useAccessibleMap({
    name: BOUNDS.name,
    regions: REGIONS,
    active,
    selected,
    onSelect: setSelected,
    kindLabel: (k) => LABEL[k as Kind] ?? k,
    panZoom,
  });
  const cam = panZoom.camera;
  return (
    <div style={{ display: "grid", gridTemplateColumns: "minmax(0, 1fr) 220px", gap: 24, alignItems: "start" }}>
      <div>
        <MapFrame map={map}>
          <svg
            {...map.svgProps}
            viewBox={cam ? `${cam.x} ${cam.y} ${cam.w} ${cam.h}` : `0 0 ${BOUNDS.width} ${BOUNDS.height}`}
            style={{ width: "100%", display: "block", background: "#0d1420", borderRadius: 4 }}
            onClick={() => setSelected(null)}
          >
            {REGIONS.map((r) => {
              const lit = active.has(r.id);
              const sel = selected === r.id;
              return (
                <g
                  key={r.id}
                  {...map.region(r.id)}
                  style={{ cursor: "pointer" }}
                  onClick={(e) => {
                    e.stopPropagation();
                    setSelected(sel ? null : r.id);
                  }}
                >
                  <rect x={r.x} y={r.y} width={r.w} height={r.h} rx={0.8}
                    fill={lit ? ACTIVE[r.kind] : STYLE[r.kind].fill}
                    stroke={lit || sel ? "#ffd23f" : STYLE[r.kind].stroke} strokeWidth={lit || sel ? 0.5 : 0.25} />
                  <text x={r.x + r.w / 2} y={r.y + r.h / 2 + 0.8} textAnchor="middle" fontSize={2.2}
                    fontFamily="ui-monospace, monospace" fill={STYLE[r.kind].text}>
                    {r.label}
                  </text>
                </g>
              );
            })}
          </svg>
        </MapFrame>
        <p style={{ display: "flex", gap: 8, alignItems: "center", marginTop: 12 }}>
          <button type="button" onClick={() => setCursor((c) => (c + 1) % STEPS.length)}>Step</button>
          <span>{map.announcement}</span>
        </p>
      </div>
      <Legend regions={REGIONS} kindLabel={(k) => LABEL[k as Kind] ?? k} />
    </div>
  );
}
