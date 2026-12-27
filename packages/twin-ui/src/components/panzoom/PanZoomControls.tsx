import type { PanZoom } from "./usePanZoom";
import "./panzoom.css";

export interface MinimapRegion {
  id: string;
  x: number;
  y: number;
  w: number;
  h: number;
}

/**
 * Zoom in, zoom out, and — once the reader has left the default view — a
 * reset button and a small overview with the visible window drawn on it.
 * Clicking the overview centres the window there.
 */
export function PanZoomControls({
  pz,
  regions,
  active,
}: {
  pz: PanZoom;
  regions: readonly MinimapRegion[];
  active?: ReadonlySet<string>;
}) {
  if (!pz.interactive) return null;
  const { width, height } = pz.bounds;
  const win = pz.camera;
  const percent = win ? Math.round((win.w / width) * 100) : 100;
  return (
    <div className="tw-panzoom" data-zoomed={pz.zoomed ? "true" : undefined}>
      <div className="tw-panzoom-buttons" role="group" aria-label="Map view">
        <button type="button" onClick={pz.zoomIn} aria-label="Zoom in" title="Zoom in (+)">
          +
        </button>
        <button
          type="button"
          onClick={pz.zoomOut}
          aria-label="Zoom out"
          title="Zoom out (−)"
          disabled={!pz.zoomed}
        >
          −
        </button>
        {pz.zoomed && (
          <button type="button" className="tw-panzoom-reset" onClick={pz.reset} title="Reset view (0)">
            Reset
          </button>
        )}
      </div>
      {pz.zoomed && win && (
        <svg
          className="tw-minimap"
          viewBox={`0 0 ${width} ${height}`}
          role="img"
          aria-label={`Overview: the view shows ${percent}% of the map's width`}
          onClick={(e) => {
            const box = e.currentTarget.getBoundingClientRect();
            if (!box.width || !box.height) return;
            pz.centre(
              ((e.clientX - box.left) / box.width) * width,
              ((e.clientY - box.top) / box.height) * height,
            );
          }}
        >
          <rect className="tw-minimap-bg" x={0} y={0} width={width} height={height} />
          {regions.map((r) => (
            <rect
              key={r.id}
              className={active?.has(r.id) ? "tw-minimap-region tw-minimap-lit" : "tw-minimap-region"}
              x={r.x}
              y={r.y}
              width={r.w}
              height={r.h}
            />
          ))}
          <rect className="tw-minimap-window" x={win.x} y={win.y} width={win.w} height={win.h} />
        </svg>
      )}
    </div>
  );
}
