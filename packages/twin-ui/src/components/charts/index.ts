export { TraceCharts } from "./TraceCharts";
export { resolveCharts, stackSegments, isConstant } from "./chartLogic";
export type { ChartSpec, ResolvedChart, LineChart, StackChart, ConstantField } from "./chartLogic";
import type { HeroCounterSpec } from "../herocounter/heroLogic";
import type { LedgerFlowSpec } from "../ledgerflow/layout";
import type { ChartSpec } from "./chartLogic";

/** The optional `viz` field of a twin's trace response (twinkit.viz.Viz). */
export type Viz = {
  heroCounters?: HeroCounterSpec[];
  ledgers?: LedgerFlowSpec[];
  charts?: ChartSpec[];
  timeline?: { costField: string; unit?: string; longestReason?: string } | null;
};
export { TraceViz } from "./TraceViz";
