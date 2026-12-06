export function Legend({
  trail,
  onTrail,
}: {
  // DCI-003: lane afterglow. Omit both and the legend is what it always was.
  trail?: boolean;
  onTrail?: (on: boolean) => void;
} = {}) {
  // Every color the die can paint, incl. the stall state the legend used to
  // omit (spec_21 #5); titles explain on hover.
  const entries: [string, string, string][] = [
    [
      "var(--mem-active)",
      "Memory / HBM transfer",
      "The memory blocks light while operands stream to shared memory.",
    ],
    [
      "var(--stall)",
      "Stalled — waiting on HBM",
      "Cores that want data the memory system hasn't delivered yet; the UI dwells here because the wait dominates real workloads.",
    ],
    [
      "var(--core-on)",
      "Core computing (MAC)",
      "A lane doing multiply-accumulate work this step.",
    ],
    [
      "var(--core-mma)",
      "Tensor MMA — whole SM",
      "Tensor-core mode: the SM's tensor units issue one matrix-multiply-accumulate consuming a whole chunk of ranks, so the SM lights as one block, not lane by lane.",
    ],
    [
      "var(--core-hot)",
      "Result written",
      "The final accumulation flushed to the output matrix.",
    ],
    [
      "var(--core-off)",
      "Core idle",
      "No cell mapped to this lane this step — small matrices cannot fill a big die.",
    ],
  ];
  return (
    <div className="an-panel">
      <h2>Legend</h2>
      <div className="legend">
        {entries.map(([color, label, explain]) => (
          <div key={label} title={explain}>
            <i style={{ background: color }} />
            {label}
          </div>
        ))}
      </div>
      {onTrail && (
        <div className="trail-row">
          <button
            type="button"
            className="trail-toggle"
            aria-pressed={!!trail}
            aria-describedby="trail-status"
            onClick={() => onTrail(!trail)}
          >
            Trail
          </button>
          <span id="trail-status" className="trail-status">
            {trail
              ? "On. A lane keeps a fading glow for a few steps after it finishes."
              : "Off. The die shows the current step only."}
          </span>
        </div>
      )}
    </div>
  );
}
