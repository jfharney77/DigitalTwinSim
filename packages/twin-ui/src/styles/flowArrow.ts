/**
 * The arrowhead the fan and pump dash lines (`.flow-slow`, `.flow-mid`,
 * `.flow-fast` in motion.css) wear under prefers-reduced-motion (DCI-115):
 * when the dashes stop moving, direction is said by a still arrow at the end
 * of each line, the way FlowLayer's static arrows say it.
 *
 * A marker has to be an element in the document, and CSS can only point at
 * it (`marker-end: url(#twin-flow-arrow)`). So one tiny, hidden-from-readers
 * <svg> holding it is added to <body> the first time a MapFrame mounts, and
 * never twice; the views draw nothing for it. `context-stroke` paints the
 * head in the line's own colour.
 */
export const FLOW_ARROW_ID = "twin-flow-arrow";

const SVG_NS = "http://www.w3.org/2000/svg";

export function ensureFlowArrowDefs(doc: Document | undefined = globalThis.document): void {
  if (!doc?.body || doc.getElementById(FLOW_ARROW_ID)) return;
  const svg = doc.createElementNS(SVG_NS, "svg");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  svg.setAttribute("width", "0");
  svg.setAttribute("height", "0");
  svg.setAttribute("data-flow-arrow-defs", "");
  // Not display:none: a marker inside an undisplayed <svg> does not render.
  svg.setAttribute("style", "position:absolute;width:0;height:0;overflow:hidden");
  const defs = doc.createElementNS(SVG_NS, "defs");
  const marker = doc.createElementNS(SVG_NS, "marker");
  marker.setAttribute("id", FLOW_ARROW_ID);
  marker.setAttribute("viewBox", "0 0 10 10");
  marker.setAttribute("refX", "8");
  marker.setAttribute("refY", "5");
  marker.setAttribute("markerUnits", "strokeWidth");
  marker.setAttribute("markerWidth", "7");
  marker.setAttribute("markerHeight", "7");
  marker.setAttribute("orient", "auto");
  const head = doc.createElementNS(SVG_NS, "path");
  head.setAttribute("d", "M 0 0 L 10 5 L 0 10 Z");
  head.setAttribute("fill", "context-stroke");
  head.setAttribute("stroke", "none");
  marker.appendChild(head);
  defs.appendChild(marker);
  svg.appendChild(defs);
  doc.body.appendChild(svg);
}
