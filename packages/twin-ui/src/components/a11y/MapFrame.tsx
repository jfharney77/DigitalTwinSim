import { useEffect, type ReactNode } from "react";
import { ensureFlowArrowDefs } from "../../styles/flowArrow";
import { PanZoomControls } from "../panzoom/PanZoomControls";
import type { AccessibleMap } from "./useAccessibleMap";
import "./a11y.css";

/**
 * Wraps a map's <svg> with what cannot live inside an SVG: the generated
 * description the diagram points at, the polite live region that says what
 * the current step lights, and the reader's camera controls. In a tour the
 * camera belongs to the tour, so the frame adds only the two text elements.
 * It also makes sure the page holds the one arrowhead marker that flow lines
 * point at under reduced motion (../../styles/flowArrow.ts).
 */
export function MapFrame({ map, children }: { map: AccessibleMap; children: ReactNode }) {
  // The still arrowhead motion.css puts on flow lines under reduced motion.
  useEffect(() => ensureFlowArrowDefs(), []);
  const text = (
    <>
      <div id={map.descriptionId} className="tw-sr-only" data-map-description="">
        {map.description}
      </div>
      {map.announcement && (
        <div className="tw-sr-only" role="status" aria-live="polite" aria-atomic="true" data-map-live="">
          {map.announcement}
        </div>
      )}
    </>
  );
  const pz = map.panZoom;
  if (!pz || pz.tourOwned) {
    return (
      <>
        {children}
        {text}
      </>
    );
  }
  return (
    <div className="tw-mapframe">
      {children}
      <PanZoomControls pz={pz} regions={map.regions} active={map.active} />
      {text}
    </div>
  );
}
