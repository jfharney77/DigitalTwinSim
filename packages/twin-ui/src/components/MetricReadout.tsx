import { useState, type ReactNode } from "react";

export type Metric = {
  label: string;
  value: ReactNode;
  /** Marks a number the twin exists to show — rendered with the accent. */
  hero?: boolean;
};

/**
 * The counters panel: a stack of label/value rows.
 *
 * Every twin has one, every twin called it something different
 * (`PowerOnCounters`, `FabricCounters`, `DetectCounters`, `Instruments`), and
 * every one of them wrote out the same `.stat` markup by hand.
 *
 * `hero` is for the field the twin exists to show — `droppedPackets`,
 * `downtimeSeconds`, `implicitTrustGrants`, `operatorActions`. Those numbers
 * are the argument; the rest is context.
 */
export function MetricReadout({
  title = "Telemetry",
  metrics,
  note,
}: {
  title?: string;
  metrics: readonly Metric[];
  note?: ReactNode;
}) {
  // At phone width the panel is a collapsible sheet (shell.css): a toggle,
  // hidden on wider screens where the panel is always whole, folds it down to
  // the hero rows. It starts open, so nothing a reader was promised (the step
  // count, the phase) is hidden until they choose to hide it.
  const [open, setOpen] = useState(true);
  return (
    <div className={open ? "an-panel tw-sheet tw-sheet-open" : "an-panel tw-sheet"}>
      <h2>{title}</h2>
      <button
        type="button"
        className="tw-sheet-toggle"
        aria-expanded={open}
        onClick={() => setOpen((was) => !was)}
      >
        {open ? "Hide" : `Show all ${metrics.length}`}
      </button>
      {metrics.map((metric) => (
        <div key={metric.label} className={metric.hero ? "stat tw-hero" : "stat"}>
          <span>{metric.label}</span>
          <span>{metric.value}</span>
        </div>
      ))}
      {note && (
        <div className="mini" style={{ marginTop: 8 }}>
          {note}
        </div>
      )}
    </div>
  );
}
