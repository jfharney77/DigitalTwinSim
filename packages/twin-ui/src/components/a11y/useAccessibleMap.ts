import { useCallback, useId, useMemo, useRef, useState } from "react";
import type { KeyboardEvent, SVGProps } from "react";
import type { PanZoom } from "../panzoom/usePanZoom";
import { familyOf, isGhostKind } from "../legend/palette";
import { describeMap, litSentence, regionName } from "./describe";
import { arrowDirection, nearestNeighbour, type MapRegion } from "./neighbour";

export interface AccessibleMapOptions {
  /** The map's name, e.g. the anatomy's `name`. */
  name: string;
  regions: readonly MapRegion[];
  /** Ids lit on the current step. */
  active?: ReadonlySet<string> | readonly string[] | null;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  /** A twin's own wording for a kind ("leaf switches" for "leaf"). */
  kindLabel?: (kind: string) => string;
  /** The reader's camera, if the map has one: its keys are handled here. */
  panZoom?: PanZoom;
}

type DataProps = { [key: `data-${string}`]: string | undefined };

export interface AccessibleMap {
  /** Spread first on the map's <svg>; attributes written after it still win. */
  svgProps: SVGProps<SVGSVGElement> & DataProps;
  /** Spread first on each region's <g>. */
  region: (id: string) => SVGProps<SVGGElement> & DataProps;
  /** The generated long description (also in the element `descriptionId` names). */
  description: string;
  descriptionId: string;
  /** What is lit on the current step, for the polite live region. */
  announcement: string;
  regions: readonly MapRegion[];
  active: ReadonlySet<string>;
  panZoom?: PanZoom;
}

const EMPTY: ReadonlySet<string> = new Set();

/**
 * Makes a map a structure a keyboard and a screen reader can use.
 *
 * - The <svg> is one tab stop (role "application", named, described from the
 *   data). On it, plus, minus and zero drive the camera and arrows pan.
 * - The regions are a second tab stop with a roving tabindex: Tab lands on the
 *   last region visited, arrow keys move to the nearest region in that
 *   direction (the rule is in neighbour.ts), Home and End go to the first and
 *   last, Enter or Space selects, Escape goes back to the whole diagram.
 * - Each region is a named button whose name carries its kind and whether the
 *   current step lights it.
 * - `announcement` goes in a polite live region (MapFrame renders it).
 */
export function useAccessibleMap({
  name,
  regions,
  active,
  selected,
  onSelect,
  kindLabel,
  panZoom,
}: AccessibleMapOptions): AccessibleMap {
  const descriptionId = useId();
  const svg = useRef<SVGSVGElement | null>(null);
  const [visited, setVisited] = useState<string | null>(null);

  const activeSet = useMemo<ReadonlySet<string>>(() => {
    if (!active) return EMPTY;
    return active instanceof Set ? (active as ReadonlySet<string>) : new Set(active as readonly string[]);
  }, [active]);
  // A map with no notion of "lit" (the physics maps colour by temperature or
  // load) says nothing about it rather than "nothing is lit".
  const hasSteps = active !== undefined && active !== null;
  // A Set made fresh on every render must not make a new description each time.
  const activeKey = regions
    .filter((r) => activeSet.has(r.id))
    .map((r) => r.id)
    .join("\u0001");
  const description = useMemo(
    () => describeMap(name, regions, hasSteps ? activeSet : null, kindLabel, !!panZoom),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [name, regions, activeKey, kindLabel, hasSteps, !!panZoom],
  );
  const announcement = useMemo(
    () => (hasSteps ? litSentence(regions, activeSet, kindLabel) : ""),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [regions, activeKey, kindLabel, hasSteps],
  );

  const byId = useMemo(() => new Map(regions.map((r) => [r.id, r])), [regions]);
  // The one region Tab reaches: the last visited, else the selected, else the first.
  const stop =
    (visited && byId.has(visited) && visited) ||
    (selected && byId.has(selected) && selected) ||
    regions[0]?.id ||
    null;

  const focusRegion = useCallback(
    (id: string) => {
      setVisited(id);
      const r = byId.get(id);
      if (r) panZoom?.revealRect(r);
      const nodes = svg.current?.querySelectorAll<SVGGElement>("[data-map-region]");
      nodes?.forEach((node) => {
        if (node.getAttribute("data-map-region") === id) node.focus();
      });
    },
    [byId, panZoom],
  );

  const attach = panZoom?.attach;
  const ref = useCallback(
    (el: SVGSVGElement | null) => {
      svg.current = el;
      attach?.(el);
    },
    [attach],
  );

  const onSvgKeyDown = useCallback(
    (e: KeyboardEvent<SVGSVGElement>) => {
      if (e.altKey || e.ctrlKey || e.metaKey) return;
      // Arrows pan only from the diagram itself; on a region they move focus.
      if (panZoom?.handleKey(e.key, e.target === e.currentTarget)) e.preventDefault();
    },
    [panZoom],
  );

  const svgProps: AccessibleMap["svgProps"] = {
    ref,
    role: "application",
    "aria-roledescription": "diagram",
    "aria-label": `${name} map`,
    "aria-describedby": descriptionId,
    tabIndex: 0,
    className: "tw-map",
    "data-zoomed": panZoom?.zoomed ? "true" : undefined,
    onKeyDown: onSvgKeyDown,
  };

  const region = (id: string): SVGProps<SVGGElement> & DataProps => {
    const r = byId.get(id);
    const lit = activeSet.has(id);
    const base = r ? regionName(r, kindLabel) : id;
    const kind = r?.kind;
    return {
      role: "button",
      tabIndex: id === stop ? 0 : -1,
      "aria-label": lit ? `${base}, lit on this step` : base,
      "aria-pressed": onSelect ? selected === id : undefined,
      "data-map-region": id,
      "data-family": kind ? familyOf(kind) : undefined,
      "data-ghost": kind && isGhostKind(kind) ? "true" : undefined,
      "data-lit": lit ? "true" : undefined,
      onFocus: () => setVisited(id),
      onKeyDown: (e: KeyboardEvent<SVGGElement>) => {
        if (e.altKey || e.ctrlKey || e.metaKey) return;
        const direction = arrowDirection(e.key);
        if (direction) {
          e.preventDefault();
          e.stopPropagation();
          const next = nearestNeighbour(regions, id, direction);
          if (next) focusRegion(next);
        } else if (e.key === "Home" || e.key === "End") {
          e.preventDefault();
          const edge = e.key === "Home" ? regions[0] : regions[regions.length - 1];
          if (edge) focusRegion(edge.id);
        } else if (e.key === "Enter" || e.key === " ") {
          // The view's own click handler decides what activating a region
          // does (select it, toggle a fan), so the keyboard does what a click does.
          e.preventDefault();
          e.currentTarget.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true }));
        } else if (e.key === "Escape") {
          e.preventDefault();
          svg.current?.focus();
        }
      },
    };
  };

  return { svgProps, region, description, descriptionId, announcement, regions, active: activeSet, panZoom };
}
