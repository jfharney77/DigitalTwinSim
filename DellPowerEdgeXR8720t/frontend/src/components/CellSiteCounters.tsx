import type { CellSitePhase, CellSiteState, SiteArithmetic } from "../types";

const PHASE_LABEL: Record<CellSitePhase, string> = {
  off: "off, no DC",
  power: "standby power only",
  boot: "booting",
  timing: "locking the clock",
  fronthaul: "radio links up",
  layer1: "layer 1 running",
  onair: "on air",
  "ptp-lost": "PTP lost, SyncE kept",
  "synce-lost": "holdover on the oscillator",
  muted: "carriers muted",
  restored: "relocked",
};

// The time-error budget the gauge is drawn against (backend/app/holdover.py).
const BUDGET_NS = 1500;

function duration(s: number): string {
  if (s >= 2 * 86400) return `${(s / 86400).toFixed(1)} days`;
  if (s >= 3600) return `${(s / 3600).toFixed(1)} h`;
  return `${(s / 60).toFixed(1)} min`;
}

// A small gauge: the time error as a share of the 1.5 us budget.
function TimeErrorGauge({ ns }: { ns: number }) {
  const pct = Math.min(100, Math.max(0, (ns / BUDGET_NS) * 100));
  const over = ns >= BUDGET_NS;
  return (
    <div
      className="te-gauge"
      role="meter"
      aria-label="time error against the 1.5 microsecond budget"
      aria-valuemin={0}
      aria-valuemax={BUDGET_NS}
      aria-valuenow={ns}
    >
      <div
        className={over ? "te-gauge-fill te-gauge-over" : "te-gauge-fill"}
        style={{ width: `${pct}%` }}
      />
    </div>
  );
}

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
      {state && state.timeErrorNs != null && (
        <>
          <div className="stat">
            <span>time error / budget</span>
            <span>
              {state.timeErrorNs.toFixed(1)} / {BUDGET_NS} ns
            </span>
          </div>
          <TimeErrorGauge ns={state.timeErrorNs} />
          <div className="stat">
            <span>{state.inHoldover ? "holdover left" : "holdover if lost now"}</span>
            <span>
              {state.holdoverLeftS != null ? duration(state.holdoverLeftS) : "—"}
            </span>
          </div>
          <div className="stat">
            <span>oscillator (estimated)</span>
            <span>
              {state.oscillator === "ocxo"
                ? "oven-controlled (module)"
                : state.oscillator === "tcxo"
                  ? "plain crystal"
                  : "—"}
            </span>
          </div>
        </>
      )}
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
        <span>radio links, full load (estimate)</span>
        <span>
          {state?.fronthaulPeakGbps != null
            ? `${state.fronthaulPeakGbps.toFixed(1)} Gb/s`
            : "0 Gb/s"}
        </span>
      </div>
      <div className="stat">
        <span>busiest radio port (estimate)</span>
        <span>
          {a && state?.fronthaulPeakGbps != null
            ? `${Math.round(a.busiestPortPercent)}% of ${a.portGbps} GbE`
            : "0%"}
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
        sectors is the number transmitting while the clock is unlocked and,
        in holdover, outside the 1.5 us budget; it reads zero throughout.
        Oscillator figures in the timing-loss scenarios are estimates. Every wattage and timing is illustrative.
        Dell documents the parts; the bring-up order is this twin&apos;s
        reading.
      </div>
    </div>
  );
}
