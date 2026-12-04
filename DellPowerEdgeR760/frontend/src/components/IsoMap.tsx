import { IsoView } from "@twinsim/twin-ui";
import type { ChassisAnatomy, ChassisRegion } from "../types";
import { KIND_ACTIVE_FILL, KIND_STYLE } from "./ChassisView";

// The isometric drawing of the same anatomy ChassisView draws top-down
// (future_enhancements/15). Depth comes from each region's optional `z` and
// `height`, which are illustrative; the colours are ChassisView's own.
export function IsoMap({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  exploded,
  peeled,
  camera,
}: {
  anatomy: ChassisAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  onHover?: (id: string | null, cx: number, cy: number) => void;
  exploded?: boolean;
  // Tour: true for a region the tour has peeled away at this step.
  peeled?: (id: string) => boolean;
  camera?: { x: number; y: number; w: number; h: number };
}) {
  return (
    <IsoView<ChassisRegion>
      width={anatomy.width}
      height={anatomy.height}
      regions={anatomy.regions}
      ariaLabel={`${anatomy.name} chassis, isometric view`}
      paint={(r, lit) => ({
        fill: lit ? KIND_ACTIVE_FILL[r.kind] : KIND_STYLE[r.kind].fill,
        stroke: KIND_STYLE[r.kind].stroke,
        text: KIND_STYLE[r.kind].text,
      })}
      active={active}
      selected={selected}
      onSelect={onSelect}
      onHover={onHover}
      exploded={exploded}
      peeled={peeled}
      camera={camera}
    />
  );
}
