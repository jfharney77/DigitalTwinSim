import { useEffect, useState } from "react";
import { fetchDriveBudget } from "../api";
import { useLevel } from "../level";
import type { DockState, DriveBudget } from "../types";

// Both bars share one scale, so a link that changes mode changes width.
const SCALE_GBPS = 120;
const UNITS_PER_GBPS = 10;
const HEIGHT = 36;

interface Segment {
  id: string;
  label: string;
  gbps: number;
}

function g(n: number): string {
  return `${Number.isInteger(n) ? n : n.toFixed(1)}`;
}

function Bar({
  id,
  title,
  capacity,
  segments,
  freeLabel,
  free,
}: {
  id: string;
  title: string;
  capacity: number;
  segments: Segment[];
  freeLabel: string;
  free: number;
}) {
  const used = segments.filter((s) => s.gbps > 0);
  let x = 0;
  const rects = used.map((s) => {
    const rect = (
      <rect
        key={s.id}
        className={`link-seg link-seg-${s.id}`}
        x={x}
        width={s.gbps * UNITS_PER_GBPS}
        height={HEIGHT}
      />
    );
    x += s.gbps * UNITS_PER_GBPS;
    return rect;
  });
  const parts = [...used.map((s) => `${s.label} ${g(s.gbps)}`), `${freeLabel} ${g(free)}`];
  const hatch = `link-hatch-${id}`;
  return (
    <div className="link-bar" data-bar={id} data-capacity={capacity}>
      <div className="link-bar-title">
        {title}: {g(capacity)} Gb/s
      </div>
      <svg
        viewBox={`0 0 ${SCALE_GBPS * UNITS_PER_GBPS} ${HEIGHT}`}
        role="img"
        aria-label={`${title}, ${g(capacity)} gigabits a second: ${parts.join(", ")}`}
      >
        <defs>
          <pattern id={hatch} width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <rect className="link-hatch-line" width="3" height="10" />
          </pattern>
        </defs>
        {rects}
        <rect x={x} width={Math.max(0, free * UNITS_PER_GBPS)} height={HEIGHT} fill={`url(#${hatch})`} />
        <rect className="link-frame" width={capacity * UNITS_PER_GBPS} height={HEIGHT} />
      </svg>
      <div className="link-key">
        {used.map((s) => (
          <span key={s.id}>
            <i className={`link-swatch link-seg-${s.id}`} />
            {s.label} {g(s.gbps)}
          </span>
        ))}
        <span>
          <i className="link-swatch link-swatch-free" />
          {freeLabel} {g(free)}
        </span>
      </div>
    </div>
  );
}

export function DriveBars({ state }: { state: DockState }) {
  const level = useLevel();
  const [budget, setBudget] = useState<DriveBudget | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [screens, setScreens] = useState(3);

  useEffect(() => {
    fetchDriveBudget()
      .then((b) => {
        setBudget(b);
        setError(null);
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!budget) return null;

  const now = budget.steps[state.step];
  const preview = budget.screens.find((p) => p.screens === screens);
  const trained = state.linkDownGbps > 0;

  return (
    <section className="link-bars">
      <h3>What is left for an external drive</h3>
      <p>{budget.orderNote}</p>
      {trained && now ? (
        <>
          <Bar
            id="down"
            title="To the dock, now"
            capacity={state.linkDownGbps}
            segments={[
              { id: "display", label: "Screens", gbps: state.displayGbps },
              { id: "usb", label: "USB", gbps: state.usbGbps },
              { id: "eth", label: "Ethernet", gbps: state.ethernetGbps },
              { id: "pcie", label: "Drive backup (PCIe)", gbps: state.pcieGbps },
            ]}
            freeLabel="Not used"
            free={now.downFreeGbps}
          />
          <Bar
            id="up"
            title="Back to the laptop, now"
            capacity={state.linkUpGbps}
            segments={[{ id: "back", label: "Returning traffic", gbps: state.upstreamGbps }]}
            freeLabel="Not used"
            free={now.upFreeGbps}
          />
          <p className="link-ceiling">
            A drive could be written at up to {g(now.ceilingGbps)} Gb/s on this step.
            {state.pcieGbps > 0 &&
              ` The backup runs at ${g(state.pcieGbps)} Gb/s, the figure this twin gave the drive, so the link is not what holds it there.`}
          </p>
        </>
      ) : (
        <p className="link-ceiling">The link is not trained yet, so there is nothing to share.</p>
      )}

      <div className="link-preview-buttons" role="group" aria-label="Number of screens to preview">
        {budget.screens.map((p) => (
          <button
            key={p.screens}
            aria-pressed={p.screens === screens}
            onClick={() => setScreens(p.screens)}
          >
            {p.screens} screen{p.screens > 1 ? "s" : ""}: {g(p.ceilingGbps)} Gb/s for a drive
          </button>
        ))}
      </div>
      {preview && (
        <Bar
          id="preview"
          title={`Preview with ${preview.screens} screen${preview.screens > 1 ? "s" : ""}${
            preview.linkMode === "boost" ? " (Bandwidth Boost)" : ""
          }`}
          capacity={preview.linkDownGbps}
          segments={[
            { id: "display", label: "Screens", gbps: preview.displayGbps },
            { id: "usb", label: "USB", gbps: preview.usbGbps },
            { id: "eth", label: "Ethernet", gbps: preview.ethernetGbps },
          ]}
          freeLabel="Left for the drive"
          free={preview.ceilingGbps}
        />
      )}
      {preview && (
        <p className="link-ceiling">
          Reading from the drive travels back to the laptop, on a {g(preview.linkUpGbps)} Gb/s path.
        </p>
      )}
      <p>{budget.priceNote}</p>
      <p className="mini">{budget.streamNote}</p>
      <p className="mini">{budget.reserveNote}</p>
    </section>
  );
}
