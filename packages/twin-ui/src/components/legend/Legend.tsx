import { FAMILY_COLOURS, FAMILY_ORDER, familyOf, isGhostKind, type KindFamily } from "./palette";
import "./legend.css";

export interface LegendProps {
  /** The map's regions; only kinds that appear here are listed. */
  regions: readonly { kind: string }[];
  /** A twin's own wording for a kind. */
  kindLabel?: (kind: string) => string;
  title?: string;
  /** Show how state is drawn (lit, failed, absent). On by default. */
  states?: boolean;
  /** What a dashed outline says on this map. */
  dashed?: string;
}

/**
 * The one legend: a row per kind family that this map actually uses, with the
 * twin's own kinds named beside it, then the state key. Nothing is listed that
 * the anatomy does not contain.
 */
export function Legend({ regions, kindLabel, title = "Blocks", states = true, dashed = "Failed" }: LegendProps) {
  const byFamily = new Map<KindFamily, string[]>();
  for (const r of regions) {
    const family = familyOf(r.kind);
    const kinds = byFamily.get(family) ?? [];
    if (!kinds.includes(r.kind)) kinds.push(r.kind);
    byFamily.set(family, kinds);
  }
  const families = FAMILY_ORDER.filter((f) => byFamily.has(f));
  const anyGhost = regions.some((r) => isGhostKind(r.kind));
  return (
    <section className="tw-legend" aria-label={title}>
      <h2>{title}</h2>
      <ul>
        {families.map((family) => {
          const c = FAMILY_COLOURS[family];
          return (
            <li key={family} data-family={family}>
              <i
                className={family === "ghost" ? "tw-legend-swatch tw-legend-dotted" : "tw-legend-swatch"}
                style={{ background: family === "ghost" ? "transparent" : c.stroke, borderColor: c.base }}
              />
              <span>
                <b>{c.label}</b>
                <em>{byFamily.get(family)!.map((k) => kindLabel?.(k) ?? k).join(", ")}</em>
              </span>
            </li>
          );
        })}
      </ul>
      {states && (
        <ul className="tw-legend-states" aria-label="How state is drawn">
          <li>
            <i className="tw-legend-swatch tw-legend-lit" />
            <span>Lit on this step: brighter, heavier outline</span>
          </li>
          <li>
            <i className="tw-legend-swatch tw-legend-dashed" />
            <span>{dashed}: dashed outline</span>
          </li>
          {anyGhost && (
            <li>
              <i className="tw-legend-swatch tw-legend-dotted" />
              <span>Absent or not built: dotted outline</span>
            </li>
          )}
        </ul>
      )}
    </section>
  );
}
