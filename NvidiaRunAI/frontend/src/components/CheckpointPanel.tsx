import type { CheckpointModel } from "../types";

// The checkpoint switch (DCI-104). Off, the day plays as it always has:
// fixed intervals and writes that cost nothing. On, the backend runs the
// same day with a write that takes time and each training workload's
// interval set from how often it is interrupted. Every figure shown here is
// read from the model the backend serves beside that trace; the three inputs
// are estimates and the panel prints each one's basis.

const minutes = (n: number) =>
  Number.isInteger(n) ? n.toLocaleString("en-US") : n.toFixed(1);

export function CheckpointPanel({
  on,
  model,
  choices,
  borrowMean,
  onToggle,
  onBorrowMean,
}: {
  on: boolean;
  model: CheckpointModel | null;
  choices: number[];
  borrowMean: number;
  onToggle: (on: boolean) => void;
  onBorrowMean: (minutes: number) => void;
}) {
  const index = Math.max(0, choices.indexOf(borrowMean));
  return (
    <section className="an-panel checkpoint-panel">
      <h2>Checkpoint intervals</h2>
      <div className="btnrow" role="group" aria-label="Checkpoint intervals">
        <button
          className={on ? "" : "primary"}
          aria-pressed={!on}
          onClick={() => onToggle(false)}
        >
          Fixed, free writes
        </button>
        <button
          className={on ? "primary" : ""}
          aria-pressed={on}
          onClick={() => onToggle(true)}
        >
          From the interruption rate
        </button>
      </div>
      {!on && (
        <div className="mini" style={{ marginTop: 8 }}>
          Every training workload here checkpoints at a fixed interval, 45 or
          60 minutes, and a write costs nothing. The other setting runs the
          same day with a write that takes time and an interval each workload
          works out from how often it expects to be interrupted: often while
          it borrows GPUs, rarely inside its own quota.
        </div>
      )}
      {on && model && (
        <>
          <label className="field" style={{ marginTop: 10 }}>
            Mean time a borrower runs before a reclaim: {minutes(borrowMean)} min
            <input
              type="range"
              className="checkpoint-mean"
              min={0}
              max={choices.length - 1}
              step={1}
              value={index}
              aria-valuetext={`${borrowMean} minutes`}
              onChange={(e) => onBorrowMean(choices[Number(e.target.value)])}
            />
          </label>
          <div className="stat">
            <span>a borrower checkpoints every</span>
            <span>{model.borrowerIntervalMinutes} min of work</span>
          </div>
          <div className="stat">
            <span>expected loss per reclaim</span>
            <span>
              {minutes(model.expectedLossMinutes)} min ({minutes(model.fixedExpectedLossMinutes)}{" "}
              at a fixed {model.fixedIntervalMinutes})
            </span>
          </div>
          <div className="stat">
            <span>lost at this day's {model.reclaimsObserved} reclaim</span>
            <span>
              {minutes(model.lostGpuMinutes)} GPU-min ({minutes(model.fixedLostGpuMinutes)} fixed)
            </span>
          </div>
          <div className="stat">
            <span>spent writing checkpoints</span>
            <span>{minutes(model.checkpointingGpuMinutes)} GPU-min (0 fixed)</span>
          </div>
          <div className="mini checkpoint-estimates" style={{ marginTop: 8 }}>
            Three inputs set these intervals and all three are estimates.
            {model.estimates.map((e) => (
              <p key={e.id}>
                {e.name}: {minutes(e.value)} {e.unit}. {e.basis}
              </p>
            ))}
            {model.caveats.map((c) => (
              <p key={c}>{c}</p>
            ))}
          </div>
        </>
      )}
    </section>
  );
}
