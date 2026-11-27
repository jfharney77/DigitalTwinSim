import type { RepairLedger, UpgradePhase, UpgradeState } from "../types";

const PHASE_LABEL: Record<UpgradePhase, string> = {
  running: "at work on 16 GB",
  shutdown: "shut down, battery isolated",
  open: "base cover off",
  remove: "old module out",
  fit: "new module seated",
  close: "closed up, power back",
  train: "first boot — memory training",
  boot: "operating system starting",
  upgraded: "at work on 64 GB",
};

export function UpgradeCounters({
  state,
  stepIndex,
  stepCount,
  solderedLedger,
  regionLabel,
}: {
  state: UpgradeState | null;
  stepIndex: number;
  stepCount: number;
  solderedLedger: RepairLedger | null;
  regionLabel: (id: string) => string;
}) {
  const cfShown = (state?.cfMainboardsReplaced ?? 0) > 0 && solderedLedger;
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
        <span>mainboards replaced</span>
        <span>{state ? state.mainboardsReplaced : 0}</span>
      </div>
      <div className="stat">
        <span>parts retired</span>
        <span>{state ? state.partsRetired : 0}</span>
      </div>
      <div className="stat">
        <span>if soldered: mainboards replaced</span>
        <span>{state ? state.cfMainboardsReplaced : 0}</span>
      </div>
      <div className="stat">
        <span>if soldered: parts retired</span>
        <span>{state ? state.cfPartsRetired : 0}</span>
      </div>
      <div className="stat">
        <span>memory installed</span>
        <span>{state ? `${state.installedMemoryGb} GB` : "0 GB"}</span>
      </div>
      <div className="stat">
        <span>memory usable</span>
        <span>{state ? `${state.usableMemoryGb} GB` : "0 GB"}</span>
      </div>
      <div className="stat">
        <span>memory speed</span>
        <span>{state && state.memorySpeedMtps > 0 ? `${state.memorySpeedMtps} MT/s` : "untrained"}</span>
      </div>
      <div className="stat">
        <span>paged to disk</span>
        <span>{state ? `${state.pagedToDiskGb} GB` : "0 GB"}</span>
      </div>
      <div className="stat">
        <span>machine power</span>
        <span>{state ? `${state.powerWatts} W` : "0 W"}</span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? `t+${state.elapsedMinutes} min` : "t+0 min"}</span>
      </div>
      {cfShown && (
        <div className="mini" style={{ marginTop: 8 }}>
          If the memory were soldered, these would leave with the mainboard:{" "}
          {solderedLedger.partsRetired.map(regionLabel).join("; ")}.
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Mainboards replaced is the number this design exists to keep at
        zero. It is computed from how each part is attached, and the "if
        soldered" rows run the same computation with the memory soldered
        down. Parts retired reads one, not zero: there is a single slot, so
        the old module leaves, intact. Module sizes and the 8533 MT/s speed
        are Dell's figures; the working set, watts and times are
        illustrative.
      </div>
    </div>
  );
}
