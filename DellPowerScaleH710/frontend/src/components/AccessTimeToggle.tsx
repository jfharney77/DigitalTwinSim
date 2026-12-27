import type { ScenarioInfo } from "../types";

/**
 * The cluster setting the second policy rule depends on. "On" plays the
 * default trace; "off" plays the atime-off scenario from /api/scenarios.
 */
export function AccessTimeToggle({
  scenarios,
  current,
  onPick,
}: {
  scenarios: ScenarioInfo[];
  current: string | null;
  onPick: (id: string | null) => void;
}) {
  const off = scenarios.find((s) => s.id === "atime-off");
  if (!off) return null;
  return (
    <section className="an-panel atime-toggle">
      <h2>Access time tracking</h2>
      <div className="btnrow" role="group" aria-label="access time tracking">
        <button
          className={current === null ? "primary" : ""}
          aria-pressed={current === null}
          onClick={() => onPick(null)}
        >
          on
        </button>
        <button
          className={current === off.id ? "primary" : ""}
          aria-pressed={current === off.id}
          onClick={() => onPick(off.id)}
        >
          off
        </button>
      </div>
      <div className="mini">
        {current === null
          ? "On: reads are recorded. In this run the file goes quiet after the project ends."
          : "Off, the OneFS default: this run reads the file every day, and no read is recorded."}
      </div>
    </section>
  );
}
