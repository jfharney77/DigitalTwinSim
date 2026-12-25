// LiveCompare: the vendor's own picture of the machine, loaded live from the
// vendor's site, beside the twin's drawing, and then every component in turn:
// the part in the picture next to the same part in the drawing.
//
// This is not PhotoKey's photograph. That one is a licensed file this site
// serves. A live picture is the vendor's, stays on the vendor's server, and is
// only pointed at: its address, its credit and the page it belongs to are data
// (`livePictures` on the anatomy, docs/IMAGE_PIPELINE.md "Live pictures").
// Nothing is copied, so when the picture cannot be reached the component says
// so, links the page, and the drawing stands alone.
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { PhotoKey } from "../photokey";
import { kindActiveFills, kindStyles } from "../legend";
import { cropFor, imageStyle, mapWindow, turned, type FrontEdge, type Point } from "./crop";
import "./livecompare.css";

export interface LiveSpot {
  regionId: string;
  points: Point[];
  /** The vendor's own number and name for the part, when the figure has one. */
  callout?: number | null;
  vendorName?: string | null;
  /** What to know when the picture and the drawing differ. */
  note?: string | null;
}

export interface LivePicture {
  id: string;
  label: string;
  /** Absolute https address on the vendor's server. */
  imageUrl: string;
  /** The page the figure belongs to; always linked. */
  pageUrl: string;
  pageLabel: string;
  /** The picture's own pixel size, so a crop keeps its proportions. */
  width: number;
  height: number;
  front: FrontEdge;
  caption: string;
  credit: string;
  hotspots: LiveSpot[];
}

export interface LiveCompareRegion {
  id: string;
  kind: string;
  label: string;
  description?: string;
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface LiveCompareProps {
  pictures: LivePicture[];
  regions: LiveCompareRegion[];
  mapWidth: number;
  mapHeight: number;
  activeId: string | null;
  onActive: (id: string | null) => void;
  onSelect?: (id: string) => void;
  /** The twin's own drawing. */
  children: ReactNode;
}

type Load = "loading" | "ready" | "failed";

/** Ask for the picture once, without telling its server which page asked. */
function usePicture(url: string): Load {
  const [state, setState] = useState<{ url: string; load: Load }>({ url, load: "loading" });
  useEffect(() => {
    let live = true;
    const img = new Image();
    img.referrerPolicy = "no-referrer";
    img.onload = () => live && setState({ url, load: "ready" });
    img.onerror = () => live && setState({ url, load: "failed" });
    setState({ url, load: "loading" });
    img.src = url;
    return () => {
      live = false;
    };
  }, [url]);
  return state.url === url ? state.load : "loading";
}

const THUMB_ASPECT = 4 / 3;

/** "Heat sink for processor 1" from Dell, "CPU 1" from the twin: one line each. */
function vendorLine(s: LiveSpot): string {
  if (s.callout != null && s.vendorName) return `Dell's figure, ${s.callout}: ${s.vendorName}`;
  if (s.vendorName) return `Dell's figure: ${s.vendorName}`;
  return "Seen in Dell's figure, not numbered there";
}

export function LiveCompare({
  pictures,
  regions,
  mapWidth,
  mapHeight,
  activeId,
  onActive,
  onSelect,
  children,
}: LiveCompareProps) {
  const [pictureId, setPictureId] = useState(pictures[0]?.id ?? "");
  const picture = pictures.find((p) => p.id === pictureId) ?? pictures[0];
  const load = usePicture(picture?.imageUrl ?? "");
  const { styles, lit } = useMemo(() => {
    const kinds = [...new Set(regions.map((r) => r.kind))];
    return { styles: kindStyles(kinds), lit: kindActiveFills(kinds) };
  }, [regions]);
  if (!picture) return <>{children}</>;

  const byId = new Map(regions.map((r) => [r.id, r]));
  const spots = picture.hotspots.filter((s) => byId.has(s.regionId) && s.points.length >= 3);
  const seen = new Set(spots.map((s) => s.regionId));
  const hidden = regions.filter((r) => !seen.has(r.id));
  const map = picture.front === "bottom" ? { width: mapHeight, height: mapWidth } : { width: mapWidth, height: mapHeight };
  const drawn = regions.map((r) => ({ region: r, box: turned(r, mapWidth, picture.front) }));

  return (
    <div className="lc">
      {pictures.length > 1 && (
        <div className="lc-pick" role="group" aria-label="Which of Dell's pictures to compare">
          {pictures.map((p) => (
            <button
              key={p.id}
              type="button"
              className={p.id === picture.id ? "lc-tab lc-tab-on" : "lc-tab"}
              aria-pressed={p.id === picture.id}
              onClick={() => setPictureId(p.id)}
            >
              {p.label}
            </button>
          ))}
        </div>
      )}

      {load === "ready" ? (
        <PhotoKey
          key={picture.id}
          photo={{ url: picture.imageUrl, caption: picture.caption, credit: picture.credit, hotspots: spots }}
          regions={regions}
          activeId={activeId}
          onActive={onActive}
          onSelect={onSelect}
        >
          {children}
        </PhotoKey>
      ) : (
        <>
          <p className="lc-status" role="status">
            {load === "loading"
              ? "Loading Dell's picture from Dell's site."
              : "Dell's picture could not be loaded, so only the drawing is shown. You may be offline, or Dell may have moved it."}
          </p>
          {children}
        </>
      )}

      <p className="lc-source">
        The picture is Dell's and is loaded from Dell's site each time; it is not copied here.{" "}
        <a href={picture.pageUrl} target="_blank" rel="noreferrer">
          {picture.pageLabel}
        </a>
        {picture.front === "bottom" && " Dell shows the front at the bottom; the drawing above has it on the left."}
      </p>

      <h3 className="lc-title">Part by part: Dell's picture and the drawing</h3>
      <ul className="lc-parts">
        {spots.map((s) => {
          const region = byId.get(s.regionId)!;
          const crop = cropFor(s.points, picture, THUMB_ASPECT);
          const box = turned(region, mapWidth, picture.front);
          const win = mapWindow(box, map, THUMB_ASPECT);
          const outline = s.points.map(([x, y]) => `${(x - crop.x) / crop.w},${(y - crop.y) / crop.h}`).join(" ");
          const on = activeId === region.id;
          return (
            <li key={region.id} className={on ? "lc-part lc-on" : "lc-part"} data-region={region.id}
                onMouseEnter={() => onActive(region.id)} onMouseLeave={() => onActive(null)}>
              <div className="lc-pair">
                <div className="lc-thumb lc-live">
                  {load === "ready" ? (
                    <>
                      <img src={picture.imageUrl} alt={`${region.label} in Dell's picture`} referrerPolicy="no-referrer"
                           style={imageStyle(crop)} />
                      <svg viewBox="0 0 1 1" preserveAspectRatio="none" aria-hidden="true">
                        <polygon className="lc-dark" points={outline} />
                        <polygon className="lc-light" points={outline} />
                      </svg>
                    </>
                  ) : (
                    <span className="lc-none">{load === "loading" ? "Loading" : "Not loaded"}</span>
                  )}
                </div>
                <svg className="lc-thumb lc-drawn" viewBox={`${win.x} ${win.y} ${win.w} ${win.h}`} role="img"
                     aria-label={`${region.label} in the drawing`}>
                  <rect x={0} y={0} width={map.width} height={map.height} fill="#0d1420" stroke="#1f2935" strokeWidth={0.5} />
                  {drawn.map(({ region: r, box: b }) => (
                    <rect key={r.id} x={b.x} y={b.y} width={b.w} height={b.h} rx={0.6}
                          fill={r.id === region.id ? lit[r.kind] : styles[r.kind].fill}
                          stroke={r.id === region.id ? "#ffffff" : styles[r.kind].stroke}
                          strokeWidth={r.id === region.id ? win.w / 60 : win.w / 260}
                          opacity={r.id === region.id ? 1 : 0.75} />
                  ))}
                </svg>
              </div>
              <button type="button" className="lc-name" onClick={() => onSelect?.(region.id)}
                      onFocus={() => onActive(region.id)} onBlur={() => onActive(null)}>
                {region.label}
              </button>
              <p className="lc-vendor">{vendorLine(s)}</p>
              {s.note && <p className="lc-note">{s.note}</p>}
            </li>
          );
        })}
      </ul>
      {hidden.length > 0 && (
        <p className="lc-hidden">
          In the drawing but not visible in this picture: {[...new Set(hidden.map((r) => r.label))].join("; ")}.
        </p>
      )}
    </div>
  );
}
