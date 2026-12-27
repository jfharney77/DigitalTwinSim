import { useMemo } from "react";
import "./traceviz.css";
import { Timeline } from "../Timeline";
import { TraceLedgerFlow } from "../ledgerflow/LedgerFlow";
import { TraceCharts } from "./TraceCharts";
import type { Viz } from "./index";

type Step = Readonly<Record<string, unknown>>;

/**
 * Everything a trace page draws under its map, from the response's `viz`
 * declaration: the proportional timeline, each declared ledger as a flow,
 * and the declared charts. A twin adds one element and declares the rest in
 * its backend; with no declaration it is the timeline alone.
 */
export function TraceViz({
  viz,
  trace,
  cursor,
  onCursor,
  reveal = "all",
  timeline = true,
}: {
  viz: Viz | null | undefined;
  trace: readonly object[];
  cursor: number;
  onCursor?: (step: number) => void;
  reveal?: "all" | "cursor";
  /** False for an app that already has its own scrubber. */
  timeline?: boolean;
}) {
  const costField = viz?.timeline?.costField ?? "cycleCost";
  const steps = useMemo(
    () =>
      (trace as readonly Step[]).map((s) => ({
        phase: typeof s.phase === "string" ? s.phase : "",
        label: typeof s.label === "string" ? s.label : undefined,
        value: typeof s[costField] === "number" ? (s[costField] as number) : 1,
      })),
    [trace, costField],
  );
  const costs = useMemo(() => steps.map((s) => s.value), [steps]);
  if (trace.length === 0) return null;
  const hasCharts = (viz?.charts?.length ?? 0) > 0;
  return (
    <div className="tw-traceviz">
      {timeline && (
        <Timeline
          steps={steps}
          cursor={cursor}
          onCursor={onCursor}
          unit={viz?.timeline?.unit || undefined}
          longestReason={viz?.timeline?.longestReason || undefined}
        />
      )}
      {viz?.ledgers?.map((ledger) => (
        <TraceLedgerFlow key={ledger.id} spec={ledger} trace={trace} cursor={cursor} />
      ))}
      {hasCharts && (
        <TraceCharts
          specs={viz?.charts}
          trace={trace}
          cursor={cursor}
          onCursor={onCursor}
          costs={timeline ? costs : undefined}
          reveal={reveal}
        />
      )}
    </div>
  );
}
