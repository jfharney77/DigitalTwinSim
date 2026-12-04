// Moving markers along a map's power, coolant and data paths
// (future_enhancements/11). The paths are data on the anatomy
// (`flowPaths`, backend twinkit.flow); the rate is a trace field.
export { FlowLayer, FlowLegend, readFlows } from "./FlowPath";
export type { FlowPathData, FlowKind, FlowState, FlowReading } from "./FlowPath";
