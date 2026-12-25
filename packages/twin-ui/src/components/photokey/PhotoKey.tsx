// PhotoKey — a real photograph beside the twin's schematic, each a key to the
// other. A region of the anatomy may carry a polygon on the photo (a hotspot,
// in normalised 0–1 photo coordinates). Point at or focus a part in either
// view and the same part is outlined in the other.
//
// The component knows nothing about any twin's map. The twin passes its own
// map as `children` (a node, or a function of the active region id) and wires
// that map's hover callback to `onActive`; PhotoKey draws the photo, the
// hotspots, the caption and the credit. The credit is always rendered.
//
// The outline is two strokes, dark under light, so one of the two clears 3:1
// against any colour in the photo (white on #0b1220 is 18:1; whatever sits
// between them is at least √18 ≈ 4.2:1 from one end).
//
// A twin may also pass line drawings (future_enhancements/08): service views
// redrawn for this repo from a vendor manual's figures. They appear as tabs
// beside the photograph, each with its own hotspots, its credit (which says
// it is a redraw) and a link to the manual it follows.
import { useId, useState, type KeyboardEvent, type ReactNode } from "react";
import { assetUrl } from "../../staticApi";
import "./photokey.css";

/** One part outlined on the photo. Points are [x, y] pairs in 0–1 photo space. */
export interface PhotoHotspot {
  regionId: string;
  points: [number, number][];
}

export interface PhotoKeyPhoto {
  url: string;
  caption: string;
  credit: string;
  hotspots?: PhotoHotspot[] | null;
}

/** A line drawing shown as a tab beside the photo. Never a vendor's own figure. */
export interface PhotoKeyLineArt {
  id: string;
  /** The tab's name, e.g. "Rear, drawn". */
  label: string;
  url: string;
  caption: string;
  /** Always rendered. States that the drawing is a redraw and of what. */
  credit: string;
  /** The manual the drawing follows. */
  sourceLabel?: string | null;
  sourceUrl?: string | null;
  hotspots?: PhotoHotspot[] | null;
}

export interface PhotoKeyRegion {
  id: string;
  label: string;
}

export interface PhotoKeyProps {
  /** The photograph, with its caption, credit and (optionally) hotspots. */
  photo: PhotoKeyPhoto;
  /** Overrides `photo.hotspots`; either may be absent, and then the photo is a plain figure. */
  hotspots?: PhotoHotspot[] | null;
  /** The anatomy's regions; only `id` and `label` are read. */
  regions: PhotoKeyRegion[];
  /** The region pointed at or focused in either view. */
  activeId: string | null;
  onActive: (id: string | null) => void;
  /** Click, Enter or Space on a hotspot — typically pins the region's details. */
  onSelect?: (id: string) => void;
  /** The twin's own schematic. A function receives the active region id. */
  children: ReactNode | ((activeId: string | null) => ReactNode);
  /** Accessible name of the photo side; defaults to the caption. */
  photoLabel?: string;
  /** Line drawings to offer as tabs beside the photo. None, and there are no tabs. */
  lineArt?: PhotoKeyLineArt[] | null;
  /** The photo tab's name when there are tabs. */
  photoTabLabel?: string;
}

const pts = (h: PhotoHotspot) => h.points.map(([x, y]) => `${x},${y}`).join(" ");

export function PhotoKey({
  photo,
  hotspots,
  regions,
  activeId,
  onActive,
  onSelect,
  children,
  photoLabel,
  lineArt,
  photoTabLabel = "Photo",
}: PhotoKeyProps) {
  const statusId = useId();
  const tabsId = useId();
  const drawings = lineArt ?? [];
  // "photo", or a drawing's id. A drawing that goes away falls back to the photo.
  const [viewId, setViewId] = useState("photo");
  const drawing = drawings.find((d) => d.id === viewId) ?? null;
  const views = [{ id: "photo", label: photoTabLabel }, ...drawings.map((d) => ({ id: d.id, label: d.label }))];
  const current = drawing ? drawing.id : "photo";
  const shown = drawing
    ? { url: drawing.url, caption: drawing.caption, credit: drawing.credit, alt: drawing.caption }
    : { url: photo.url, caption: photo.caption, credit: photo.credit, alt: photoLabel ?? photo.caption };
  const noun = drawing ? "drawing" : "photo";
  const labelOf = new Map(regions.map((r) => [r.id, r.label || r.id]));
  // A hotspot whose region the anatomy does not have is dropped, not drawn.
  const spots = (drawing ? drawing.hotspots ?? [] : hotspots ?? photo.hotspots ?? []).filter(
    (h) => labelOf.has(h.regionId) && h.points.length >= 3,
  );
  const onPhoto = new Set(spots.map((h) => h.regionId));
  const activeLabel = activeId ? labelOf.get(activeId) : undefined;

  const status = !spots.length
    ? ""
    : !activeId || !activeLabel
      ? `Point at a part in the ${noun} or the diagram to find it in the other.`
      : onPhoto.has(activeId)
        ? `${activeLabel}, outlined in both views.`
        : `${activeLabel} cannot be seen in this ${noun}.`;

  const onKey = (e: KeyboardEvent, id: string) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      onSelect?.(id);
    } else if (e.key === "Escape") {
      (e.currentTarget as SVGGElement).blur();
    }
  };

  // Tabs follow the ARIA pattern: one tab stop, arrows move and select.
  const onTabKey = (e: KeyboardEvent<HTMLButtonElement>) => {
    const i = views.findIndex((v) => v.id === current);
    const next =
      e.key === "ArrowRight" ? (i + 1) % views.length
        : e.key === "ArrowLeft" ? (i - 1 + views.length) % views.length
          : e.key === "Home" ? 0
            : e.key === "End" ? views.length - 1
              : -1;
    if (next < 0) return;
    e.preventDefault();
    setViewId(views[next].id);
    onActive(null);
    const tabs = e.currentTarget.parentElement?.querySelectorAll<HTMLButtonElement>('[role="tab"]');
    tabs?.[next]?.focus();
  };

  return (
    <div className="pk">
      <figure
        className={drawing ? "pk-photo pk-drawing" : "pk-photo"}
        {...(drawings.length > 0
          ? { role: "tabpanel", id: `${tabsId}-panel`, "aria-labelledby": `${tabsId}-${current}` }
          : {})}
      >
        {drawings.length > 0 && (
          <div className="pk-tabs" role="tablist" aria-label="Views of the machine">
            {views.map((v) => (
              <button
                key={v.id}
                type="button"
                role="tab"
                id={`${tabsId}-${v.id}`}
                className={v.id === current ? "pk-tab pk-tab-on" : "pk-tab"}
                aria-selected={v.id === current}
                aria-controls={`${tabsId}-panel`}
                tabIndex={v.id === current ? 0 : -1}
                onClick={() => {
                  setViewId(v.id);
                  onActive(null);
                }}
                onKeyDown={onTabKey}
              >
                {v.label}
              </button>
            ))}
          </div>
        )}
        <div className="pk-frame">
          {/* A live picture (LiveCompare) is on the vendor's server; do not tell it which page asked. */}
          <img key={shown.url} src={assetUrl(shown.url)} alt={shown.alt}
               referrerPolicy={/^https?:/.test(shown.url) ? "no-referrer" : undefined} />
          {spots.length > 0 && (
            <svg
              className="pk-overlay"
              viewBox="0 0 1 1"
              preserveAspectRatio="none"
              role="group"
              aria-label={`Parts outlined on the ${noun}`}
            >
              {spots.map((h) => {
                const on = h.regionId === activeId;
                return (
                  <g
                    key={h.regionId}
                    className={on ? "pk-hotspot pk-on" : "pk-hotspot"}
                    data-region={h.regionId}
                    tabIndex={0}
                    role="button"
                    aria-label={`${labelOf.get(h.regionId)}: show in the diagram`}
                    aria-describedby={statusId}
                    onMouseEnter={() => onActive(h.regionId)}
                    onMouseLeave={() => onActive(null)}
                    onFocus={() => onActive(h.regionId)}
                    onBlur={() => onActive(null)}
                    onClick={() => onSelect?.(h.regionId)}
                    onKeyDown={(e) => onKey(e, h.regionId)}
                  >
                    <polygon className="pk-dark" points={pts(h)} />
                    <polygon className="pk-light" points={pts(h)} />
                  </g>
                );
              })}
            </svg>
          )}
        </div>
        <figcaption>
          {shown.caption}
          <span className="pk-credit">{shown.credit}</span>
          {drawing?.sourceUrl && (
            <a className="pk-source" href={drawing.sourceUrl} target="_blank" rel="noreferrer">
              {drawing.sourceLabel || "The manual this drawing follows"}
            </a>
          )}
        </figcaption>
      </figure>
      <div className="pk-schematic">
        {typeof children === "function" ? children(activeId) : children}
      </div>
      {status && (
        <p className="pk-status" id={statusId} aria-live="polite">
          {status}
        </p>
      )}
    </div>
  );
}
