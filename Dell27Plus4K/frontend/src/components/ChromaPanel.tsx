import { useEffect, useRef, useState } from "react";
import type { ChromaResponse, ChromaStrip } from "../types";

// What 4:2:2 costs, drawn on a few magnified pixels (TI-005). Every pixel
// value and number comes from backend/app/chroma.py.

const ZOOM = 10;

/** White where nothing changed, darker red the larger the error. */
function errorColour(error: number): string {
  const t = Math.min(1, error / 160);
  const mix = (from: number, to: number) => Math.round(from + (to - from) * t);
  return `rgb(${mix(255, 110)}, ${mix(255, 0)}, ${mix(255, 20)})`;
}

function Grid({
  strip,
  pixels,
  zoom,
  name,
  label,
}: {
  strip: ChromaStrip;
  pixels: string[];
  zoom: number;
  name: string;
  label: string;
}) {
  return (
    <svg
      className={name}
      role="img"
      aria-label={label}
      viewBox={`0 0 ${strip.width} ${strip.height}`}
      style={{ width: strip.width * zoom, maxWidth: "100%" }}
      shapeRendering="crispEdges"
    >
      {pixels.map((fill, i) => (
        <rect
          key={i}
          x={i % strip.width}
          y={Math.floor(i / strip.width)}
          width={1}
          height={1}
          fill={fill}
        />
      ))}
    </svg>
  );
}

export function ChromaPanel({ data }: { data: ChromaResponse }) {
  const [stripId, setStripId] = useState("red-on-blue");
  const [showError, setShowError] = useState(false);
  const panel = useRef<HTMLDivElement>(null);
  const strip = data.strips.find((s) => s.id === stripId) ?? data.strips[0];

  // The panel arrives after the fetch, so a #chroma link needs this.
  useEffect(() => {
    const show = () => {
      if (window.location.hash === "#chroma") panel.current?.scrollIntoView();
    };
    show();
    window.addEventListener("hashchange", show);
    return () => window.removeEventListener("hashchange", show);
  }, []);

  return (
    <div className="an-panel chroma" id="chroma" ref={panel}>
      <h2>What 4:2:2 costs</h2>
      <p className="chroma-text">{data.summary}</p>
      <div className="btnrow chroma-picks" role="group" aria-label="Test strip">
        {data.strips.map((s) => (
          <button
            key={s.id}
            className={s.id === strip.id ? "active" : ""}
            aria-pressed={s.id === strip.id}
            onClick={() => setStripId(s.id)}
          >
            {s.label}
          </button>
        ))}
      </div>
      <div className="mini">Sent, magnified {ZOOM} times</div>
      <Grid
        strip={strip}
        pixels={strip.source}
        zoom={ZOOM}
        name="chroma-grid"
        label={`${strip.label} as sent`}
      />
      <div className="mini">
        {showError
          ? "Where it differs: darker red is a larger error"
          : `Arrives as 4:2:2, magnified ${ZOOM} times`}
      </div>
      <Grid
        strip={strip}
        pixels={showError ? strip.error.map(errorColour) : strip.received}
        zoom={ZOOM}
        name="chroma-grid chroma-received"
        label={strip.description}
      />
      <label className="chroma-toggle">
        <input
          type="checkbox"
          checked={showError}
          onChange={(e) => setShowError(e.target.checked)}
        />
        Show the error instead of the picture
      </label>
      <div className="mini">At 1:1, sent then received</div>
      <div className="chroma-inset">
        <Grid strip={strip} pixels={strip.source} zoom={1} name="" label={`${strip.label} as sent, 1:1`} />
        <Grid strip={strip} pixels={strip.received} zoom={1} name="" label={`${strip.label} as received, 1:1`} />
      </div>
      <p className="chroma-text chroma-takeaway">{strip.takeaway}</p>
      <p className="mini">{data.displayNote}</p>
      <p className="mini">{data.method}</p>
      <p className="mini">{data.offered}</p>
    </div>
  );
}
