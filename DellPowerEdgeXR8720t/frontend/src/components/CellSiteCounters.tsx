import type { CellSitePhase, CellSiteState, SiteArithmetic } from "../types";

const PHASE_LABEL: Record<CellSitePhase, string> = {
  off: "off, no DC",
  power: "standby power only",
  boot: "booting",
  timing: "locking the clock",
  fronthaul: "radio links up",
  layer1: "layer 1 running",
  onair: "on air",
};

export function CellSiteCounters({
  state,
  arithmetic,
  stepIndex,
  stepCount,
}: {
  state: CellSiteState | null;
  arithmetic: SiteArithmetic | null;
  stepIndex: number;
  stepCount: number;
}) {
  const a = arithmetic;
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
        <span>servers per site</span>
        <span>{state ? state.serversPerSite : "—"}</span>
      </div>
      <div className="stat">
        <span>accelerator cards</span>
        <span>{state ? state.acceleratorCards : "—"}</span>
      </div>
      <div className="stat">
        <span>unsynced sectors</span>
        <span>{state ? state.unsyncedSectors : 0}</span>
      </div>
      <div className="stat">
        <span>clock</span>
        <span>
          {state
            ? state.timingLocked
              ? "locked"
              : state.frequencyLocked
                ? "frequency only"
                : "not locked"
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>cores online</span>
        <span>{state ? `${state.coresOnline} / ${a?.sledCores ?? 72}` : "—"}</span>
      </div>
      <div className="stat">
        <span>fronthaul links up</span>
        <span>
          {state
            ? `${state.fronthaulLinksUp} / ${a?.fronthaulPortsNeeded ?? 18}`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>layer 1</span>
        <span>{state ? (state.phyRunning ? "running" : "not started") : "—"}</span>
      </div>
      <div className="stat">
        <span>sectors on air (illustrative)</span>
        <span>{state ? `${state.sectorsOnAir} / ${a?.sectors ?? 3}` : "—"}</span>
      </div>
      <div className="stat">
        <span>sled power (illustrative)</span>
        <span>{state ? `${state.powerWatts} W` : "0 W"}</span>
      </div>
      <div className="stat">
        <span>fans</span>
        <span>{state ? `${state.fanPercent}%` : "0%"}</span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? `t+${state.elapsedSeconds}s` : "t+0s"}</span>
      </div>
      {a && (
        <>
          <h2 style={{ marginTop: 14 }}>Why one sled</h2>
          <div className="stat">
            <span>ports needed / on sled</span>
            <span>
              {a.portsNeeded} / {a.sledPorts}
            </span>
          </div>
          <div className="stat">
            <span>cores needed / on sled</span>
            <span>
              {a.coresNeeded} / {a.sledCores}
            </span>
          </div>
          <div className="stat">
            <span>with a {a.previousPorts}-port sled</span>
            <span>{a.previousServersPerSite} servers</span>
          </div>
          <div className="stat">
            <span>with {a.hccCores} cores</span>
            <span>{a.hccServersPerSite} servers</span>
          </div>
          <div className="mini" style={{ marginTop: 8 }}>
            {a.note}
          </div>
        </>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Servers per site is computed from the site and the sled, not typed
        in. Accelerator cards is counted from the cards fitted. Unsynced
        sectors is the number transmitting while the clock is unlocked; it
        reads zero throughout. Every wattage and timing is illustrative.
        Dell documents the parts; the bring-up order is this twin&apos;s
        reading.
      </div>
    </div>
  );
}
