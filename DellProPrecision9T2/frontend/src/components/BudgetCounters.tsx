import type { BudgetPhase, BudgetState, WhyRow } from "../types";
import { WhyBars } from "./WhyBars";

const PHASE_LABEL: Record<BudgetPhase, string> = {
  off: "off, plugged in",
  idle: "idle at the desktop",
  render: "rendering on one 600 W card",
  ask: "idle, a second card wanted",
  "second-600": "on paper: a second 600 W card",
  "dual-max-q": "on paper: two 300 W Max-Q cards",
  "pair-idle": "the pair build, idle",
  "pair-render": "rendering on the pair",
  done: "done, back to idle",
};

const cards = (big: number, small: number) =>
  [big ? `${big} × 600 W` : "", small ? `${small} × 300 W` : ""].filter(Boolean).join(", ") || "none";

export function BudgetCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: BudgetState | null;
  stepIndex: number;
  stepCount: number;
}) {
  const w = (n: number | undefined) => `${(n ?? 0).toLocaleString("en-US")} W`;
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <div className="stat">
        <span>phase</span>
        <span>{state ? PHASE_LABEL[state.phase] : "—"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>supply rating</span>
        <span>{w(state?.psuRatingWatts)}</span>
      </div>
      <div className="stat">
        <span>cards installed</span>
        <span>{state ? cards(state.cards600W, state.cards300W) : "—"}</span>
      </div>
      <div className="stat">
        <span>processor</span>
        <span>{w(state?.cpuWatts)}</span>
      </div>
      <div className="stat">
        <span>card position 1</span>
        <span>{w(state?.cardAWatts)}</span>
      </div>
      <div className="stat">
        <span>card position 2</span>
        <span>{w(state?.cardBWatts)}</span>
      </div>
      <div className="stat">
        <span>everything else</span>
        <span>{w(state?.restWatts)}</span>
      </div>
      <div className="stat">
        <span>running DC load (the sum)</span>
        <span>
          {w(state?.dcWatts)} · {state?.loadPercent ?? 0}%
        </span>
      </div>
      <div className="stat">
        <span>running, over the rating</span>
        <span>{w(state?.overBudgetWatts)}</span>
      </div>
      <div className="stat">
        <span>on paper, cards weighed</span>
        <span>{state ? cards(state.paperCards600W, state.paperCards300W) : "—"}</span>
      </div>
      <div className="stat">
        <span>on paper, the sum</span>
        <span>
          {w(state?.paperDcWatts)} · {state?.paperLoadPercent ?? 0}%
        </span>
      </div>
      <div className="stat">
        <span>on paper, over the rating</span>
        <span className="paper-over-stat">{w(state?.paperOverWatts)}</span>
      </div>
      <div className="stat">
        <span>story clock (illustrative)</span>
        <span>{state ? `t+${state.elapsedSeconds}s` : "t+0s"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Two sums against one rating. The running load is what the machine
        draws at this step and never passes the supply. The paper sum is the
        build being weighed at its listed watts plus the allowance; it passes
        the rating on one step, for the pair Dell does not list. Supply,
        processor and card watts are Dell's, NVIDIA's or AMD's figures. The
        140 W allowance, the idle figures and the clock are this twin's
        estimates.
      </div>
    </div>
  );
}

// The five builds that show the menu's shape.
export function WhyPanel({ rows }: { rows: WhyRow[] }) {
  if (rows.length === 0) return null;
  const n = (v: number) => v.toLocaleString("en-US");
  return (
    <div className="an-panel why-panel">
      <h2>Why this pair</h2>
      <WhyBars rows={rows} />
      <div className="tw-sr-only">
        <table className="fit-table">
          <thead>
            <tr>
              <th>Build</th>
              <th>Processor</th>
              <th>Cards</th>
              <th>Rest (estimate)</th>
              <th>Sum</th>
              <th>Supply</th>
              <th>Result</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id}>
                <td>
                  {r.label}
                  {r.listed ? "" : ", not listed by Dell"}
                </td>
                <td>
                  {r.cpuName}, {r.cpuWatts} W
                </td>
                <td>
                  {r.cardsLabel}, {n(r.gpuWatts)} W
                </td>
                <td>{r.restWatts} W</td>
                <td>{n(r.totalWatts)} W</td>
                <td>{n(r.supplyWatts)} W</td>
                <td>
                  {r.fits
                    ? `fits at ${r.loadPercent}%, ${n(r.headroomWatts)} W spare`
                    : `over by ${n(r.overWatts)} W`}
                  {r.smallerSupplyWatts !== null
                    ? `; ${r.smallerLoadPercent}% of the ${n(r.smallerSupplyWatts)} W supply`
                    : ""}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <ul className="mini why-notes">
        {rows.map((r) => (
          <li key={r.id}>
            {r.label}: {r.cpuName} + {r.cardsLabel} = {n(r.totalWatts)} W.{" "}
            {r.fits
              ? `${r.loadPercent}% of the ${n(r.supplyWatts)} W supply`
              : `${n(r.overWatts)} W over the ${n(r.supplyWatts)} W supply`}
            {r.fits && r.smallerSupplyWatts !== null
              ? `; ${r.smallerLoadPercent}% of the ${n(r.smallerSupplyWatts)} W`
              : ""}
            .{r.listed ? "" : " Not on Dell's list."}
          </li>
        ))}
      </ul>
      <div className="mini" style={{ marginTop: 8 }}>
        Each bar is the processor's listed watts, the cards' maximum power
        and the same 140 W for everything else, against the smallest supply
        that holds the sum (the largest when none does). The bold row is the
        build the trace starts on. Processor and supply figures are Dell's
        listing; Dell prints (600W) and (300W) for the RTX PRO 6000 and its
        Max-Q version, and the other cards' watts are NVIDIA's. The 140 W is
        this twin's estimate. A sum is a necessary test, not Dell's whole
        one.
      </div>
    </div>
  );
}
