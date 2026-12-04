// An optional isometric, explodable view of a chassis map
// (future_enhancements/15). Regions carry optional `z` and `height`; a twin
// whose anatomy has neither never shows the switch and draws as before.
export { IsoView, IsoSwitch, hasDepth, levelsOf, paintOrder, project, readIsoMode, writeIsoMode, useIsoMode } from "./IsoView";
export type { IsoViewProps, IsoRegion, IsoPaint, IsoMode } from "./IsoView";
