import { BudgetBar } from "./BudgetBar";
import type { BudgetPhase, BudgetState, BuildRow, SensitivityCell } from "../types";

const PHASE_LABEL: Record<BudgetPhase, string> = {
  off: "off at the supply",
  standby: "standby",
  post: "self-test",
  desktop: "idle at the desktop",
  "game-load": "a game running",
  "cpu-burst": "level load: processor at its limit",
  "both-limits": "processor and card at their limits",
  done: "back at the desktop",
};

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
        <span>unspent of the 500 W</span>
        <span data-counter="headroom">{w(state?.headroomWatts)}</span>
      </div>
      <div className="stat">
        <span>over the rating</span>
        <span>{w(state?.overBudgetWatts)}</span>
      </div>
      <div className="stat">
        <span>processor, at the package</span>
        <span>{w(state?.cpuPackageWatts)}</span>
      </div>
      <div className="stat">
        <span>lost in its regulators (estimate)</span>
        <span>{w(state?.vrmLossWatts)}</span>
      </div>
      <div className="stat">
        <span>processor rail + card + rest</span>
        <span>
          {state ? `${state.cpuRailWatts} + ${state.gpuWatts} + ${state.restWatts} = ` : ""}
          {w(state?.dcLoadWatts)}
        </span>
      </div>
      <div className="stat">
        <span>load on the supply</span>
        <span>{state ? `${state.loadPercent}%` : "0%"}</span>
      </div>
      <div className="stat">
        <span>efficiency (Platinum minimum)</span>
        <span>{state ? `${state.efficiencyPercent}%` : "—"}</span>
      </div>
      <div className="stat">
        <span>from the wall</span>
        <span>{w(state?.wallWatts)}</span>
      </div>
      <div className="stat">
        <span>heat in the supply</span>
        <span>{w(state?.supplyHeatWatts)}</span>
      </div>
      <div className="stat">
        <span>builds with no supply listed</span>
        <span>{state ? `${state.buildsWithoutAListedSupply} of 6` : "—"}</span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? `t+${state.elapsedSeconds}s` : "t+0s"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Published: the 500 W supply (Dell), the card's 180 W and the 600 W
        NVIDIA asks for, the processor's 182 W limit (Intel's figure, read
        from Wikipedia) and the Platinum efficiency minimums. Estimates: the
        regulators' 90%, the 40 W for everything else, every figure below
        the two limits, and the timings. Below 20% load no efficiency is
        certified, and the flat 90% used there flatters standby.
      </div>
    </div>
  );
}

// Every pairing on Dell's page with both parts at their limits, against the
// one supply the page shows.
export function BuildTable({ rows }: { rows: BuildRow[] }) {
  if (rows.length === 0) return null;
  return (
    <section className="an-card builds">
      <h3 className="cat-name">Every listed pairing, at both limits</h3>
      <p className="mini">
        The same sum for each processor and card Dell lists for this desktop. Dell's page shows
        a supply for the first pairing only. The others are counted here, not modelled: the
        trace never plays them.
      </p>
      {rows.map((r) => (
        <div key={r.id} className={r.built ? "build build-built" : "build"} data-build={r.id}>
          <h4>
            {r.name}
            <span className="mini">
              {" "}
              {r.listedBuilds} of Dell's builds ·{" "}
              {r.listedSupplyWatts === null ? "no supply listed" : `${r.listedSupplyWatts} W supply listed`}
            </span>
          </h4>
          <BudgetBar
            compact
            title={`${r.name} at both limits`}
            ratedW={500}
            nvidiaW={r.nvidiaRequiredWatts}
            terms={{
              cpuPackageWatts: r.cpuMaxWatts,
              vrmLossWatts: r.cpuRailWatts - r.cpuMaxWatts,
              gpuWatts: r.cardWatts,
              restWatts: r.restWatts,
            }}
          />
          <p className="mini">
            {r.cpuRailWatts} + {r.cardWatts} + {r.restWatts} = {r.dcLoadWatts} W (estimate),{" "}
            <span className={r.fitsSupply ? "fit-yes" : "fit-no"}>
              {r.fitsSupply
                ? `${r.headroomOnSupplyWatts} W inside 500 W`
                : `${-r.headroomOnSupplyWatts} W over 500 W`}
            </span>
            . NVIDIA's {r.nvidiaRequiredWatts} W would leave {r.nvidiaMarginWatts} W beyond this
            load. {r.note}
          </p>
        </div>
      ))}
    </section>
  );
}

// The both-limits headroom with the two estimates moved.
export function SensitivityTable({ cells }: { cells: SensitivityCell[] }) {
  if (cells.length === 0) return null;
  const rests = [...new Set(cells.map((c) => c.restWatts))];
  const effs = [...new Set(cells.map((c) => c.vrmEfficiencyPercent))];
  const at = (e: number, r: number) => cells.find((c) => c.vrmEfficiencyPercent === e && c.restWatts === r)!;
  return (
    <div className="an-panel">
      <h2>What the 78 W rests on</h2>
      <table className="fit-table sensitivity">
        <thead>
          <tr>
            <th>Regulators</th>
            {rests.map((r) => (
              <th key={r}>Rest {r} W</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {effs.map((e) => (
            <tr key={e}>
              <th scope="row">{e}%</th>
              {rests.map((r) => (
                <td key={r} className={e === 90 && r === 40 ? "fit-yes" : ""}>
                  {at(e, r).headroomWatts} W
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <div className="mini" style={{ marginTop: 8 }}>
        Unspent watts at both limits if the two estimates were different.
        Neither the regulators' efficiency nor the draw of everything else
        is published. The headroom stays above zero across this range.
      </div>
    </div>
  );
}
