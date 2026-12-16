import type { JobPlacement, ServerRegion, Wiring } from "../types";

const list = (slots: number[]) =>
  slots.length > 1
    ? `${slots.slice(0, -1).join(", ")} and ${slots[slots.length - 1]}`
    : `${slots[0]}`;

const split = (cross: number, same: number) =>
  cross + same === 1
    ? `the one pair ${cross ? "crosses" : "does not cross"}`
    : `${cross} of ${cross + same} pairs cross`;

function jobText(job: JobPlacement, cageCards: number): string {
  const placed = `A job of ${job.cards} cards in a full cage, placed in slots ${list(
    job.slots,
  )}: ${split(job.crossPairs, job.samePairs)}.`;
  // A job that fills the cage leaves no choice of slots to compare.
  if (job.cards === cageCards) return placed;
  const dell = ` With only ${job.cards} cards fitted, Dell's install order uses slots ${list(
    job.dellSlots,
  )}: ${split(job.dellCrossPairs, job.dellSamePairs)}.`;
  return placed + dell;
}

// The wiring view's controls and readout. Every count is the backend's
// (app/topology.py); only the two picked cards are compared here.
export function WiringPanel({
  wiring,
  wired,
  regions,
  on,
  onToggle,
  jobCards,
  onJob,
  pair,
  onClearPair,
  cageCards,
}: {
  wiring: Wiring;
  wired: Wiring["populations"][number];
  regions: ServerRegion[];
  on: boolean;
  onToggle: () => void;
  jobCards: number | null;
  onJob: (cards: number | null) => void;
  pair: string[];
  onClearPair: () => void;
  cageCards: number;
}) {
  const job = wired.jobs.find((j) => j.cards === jobCards) ?? null;
  const [a, b] = pair.map((id) => regions.find((r) => r.id === id));
  return (
    <div className="wiring-panel">
      <div className="pop-switch" role="group" aria-label="Wiring view">
        <button className={on ? "active" : ""} aria-pressed={on} onClick={onToggle}>
          Wiring
        </button>
        {on &&
          wired.jobs.map((j) => (
            <button
              key={j.cards}
              className={j.cards === jobCards ? "active" : ""}
              aria-pressed={j.cards === jobCards}
              onClick={() => onJob(j.cards === jobCards ? null : j.cards)}
            >
              {j.cards}-card job
            </button>
          ))}
        {on && pair.length > 0 && <button onClick={onClearPair}>Clear cards</button>}
      </div>
      {on && (
        <>
          <p className="wiring-counts" aria-live="polite">
            Full cage: {split(wired.crossPairs, wired.samePairs)} between
            processors. {job ? jobText(job, cageCards) : ""}
          </p>
          <p className="wiring-pair" aria-live="polite">
            {a && b
              ? a.processor === b.processor
                ? `${a.label} and ${b.label} are both on processor ${a.processor}.`
                : `${a.label} and ${b.label} are attached to different processors, ${a.processor} and ${b.processor}.`
              : "Pick two cards on the map to light their path."}
          </p>
          <p className="mini">{wiring.caption}</p>
          <p className="mini">{wiring.unknown}</p>
        </>
      )}
    </div>
  );
}
