import type { PopulatePhase, PopulateState } from "../types";

const PHASE_LABEL: Record<PopulatePhase, string> = {
  empty: "empty board",
  filling: "filling the white-tab slots",
  onedpc: "one DIMM on every channel",
  odd: "a count Dell does not allow",
  doubling: "two DIMMs per channel, some channels empty",
  twodpc: "two DIMMs on every channel",
  denser: "one larger DIMM on every channel",
};

function fmtGb(gb: number): string {
  return `${gb.toLocaleString("en-US")} GB`;
}

// Every number here is a field of the trace step; nothing is computed in the
// frontend (backend/app/engine.py: evaluate()).
export function PopulateCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: PopulateState | null;
  stepIndex: number;
  stepCount: number;
}) {
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <div className="stat">
        <span>build</span>
        <span>{state ? PHASE_LABEL[state.phase] : "none"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "0 / 0"}</span>
      </div>
      <div className="stat">
        <span>DIMMs installed</span>
        <span>
          {state
            ? `${state.dimmsInstalled} of ${state.slotsTotal} × ${state.dimmGb} GB (${state.dimmRank})`
            : "0"}
        </span>
      </div>
      <div className="stat">
        <span>capacity</span>
        <span className="pop-capacity">{fmtGb(state?.capacityGb ?? 0)}</span>
      </div>
      <div className="stat">
        <span>channels with a DIMM</span>
        <span>{state ? `${state.channelsPopulated} of ${state.channelDimms.length}` : "0"}</span>
      </div>
      <div className="stat">
        <span>channels with one / with two</span>
        <span>{state ? `${state.channelsWithOne} / ${state.channelsWithTwo}` : "0 / 0"}</span>
      </div>
      <div className="stat">
        <span>memory bus speed</span>
        <span>{state && state.busMts > 0 ? `${state.busMts.toLocaleString("en-US")} MT/s` : "no memory"}</span>
      </div>
      <div className="stat">
        <span>bandwidth ceiling</span>
        <span className="pop-bandwidth">
          {state ? `${state.bandwidthGbps.toFixed(1)} GB/s` : "0.0 GB/s"}
        </span>
      </div>
      <div className="stat">
        <span>share of the 12-DIMM ceiling</span>
        <span>{state ? `${state.bandwidthPercentOfPeak.toFixed(1)}%` : "0.0%"}</span>
      </div>
      <div className="stat">
        <span>channels balanced</span>
        <span className="pop-flag">{state ? (state.balanced ? "yes" : "no: unbalanced") : "yes"}</span>
      </div>
      <div className="stat">
        <span>a build Dell allows</span>
        <span className="pop-flag">{state ? (state.dellAllowed ? "yes" : "no") : "yes"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Watch capacity and the bandwidth ceiling. They rise together up to
        twelve DIMMs and part company after it. Slot and channel counts, the
        speeds at one and two DIMMs per channel, the allowed DIMM counts and
        the slot order are from Dell&apos;s manual. The 64 GB module is an
        illustrative choice from Dell&apos;s list. The bandwidth ceiling is
        arithmetic (channels × MT/s × 8 bytes), not a measurement. The speed
        on the 13-DIMM step, and the reading of 16 and 20 DIMMs as eight and
        ten doubled channels, are this twin&apos;s and not Dell&apos;s
        statements.
      </div>
    </div>
  );
}
