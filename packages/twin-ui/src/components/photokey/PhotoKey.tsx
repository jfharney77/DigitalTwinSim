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
import { useId, type KeyboardEvent, type ReactNode } from "react";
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
}: PhotoKeyProps) {
  const statusId = useId();
  const labelOf = new Map(regions.map((r) => [r.id, r.label || r.id]));
  // A hotspot whose region the anatomy does not have is dropped, not drawn.
  const spots = (hotspots ?? photo.hotspots ?? []).filter(
    (h) => labelOf.has(h.regionId) && h.points.length >= 3,
  );
  const onPhoto = new Set(spots.map((h) => h.regionId));
  const activeLabel = activeId ? labelOf.get(activeId) : undefined;

  const status = !spots.length
    ? ""
    : !activeId || !activeLabel
      ? "Point at a part in the photo or the diagram to find it in the other."
      : onPhoto.has(activeId)
        ? `${activeLabel}, outlined in both views.`
        : `${activeLabel} cannot be seen in this photo.`;

  const onKey = (e: KeyboardEvent, id: string) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      onSelect?.(id);
    } else if (e.key === "Escape") {
      (e.currentTarget as SVGGElement).blur();
    }
  };

  return (
    <div className="pk">
      <figure className="pk-photo">
        <div className="pk-frame">
          <img src={assetUrl(photo.url)} alt={photoLabel ?? photo.caption} />
          {spots.length > 0 && (
            <svg
              className="pk-overlay"
              viewBox="0 0 1 1"
              preserveAspectRatio="none"
              role="group"
              aria-label="Parts outlined on the photo"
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
          {photo.caption}
          <span className="pk-credit">{photo.credit}</span>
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
