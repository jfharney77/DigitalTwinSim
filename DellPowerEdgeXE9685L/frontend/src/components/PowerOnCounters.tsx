import type {
  FeedRack,
  FeedState,
  PowerOnPhase,
  PowerOnState,
  RackArithmetic,
} from "../types";

const PHASE_LABEL: Record<PowerOnPhase, string> = {
  off: "off — racked, hosed",
  coolant: "coolant flowing",
  standby: "standby, iDRAC awake",
  post: "host POST, fans on",
  gpuinit: "GPUs waking, HBM training",
  fuse: "NVLink domain fused",
  fabric: "NICs training",
  load: "full load",
  "feed-lost": "one feed lost",
  capped: "GPUs capped",
  "feed-restored": "feed restored",
};

function fmtWatts(w: number): string {
  return w >= 10_000
    ? `${Math.round(w / 100) / 10} kW`
    : `${w.toLocaleString("en-US")} W`;
}

function fmtKw(w: number): string {
  return `${Math.round(w / 100) / 10} kW`;
}

export function PowerOnCounters({
  state,
  rack,
  feedRack,
  stepIndex,
  stepCount,
}: {
  state: PowerOnState | null;
  rack: RackArithmetic | null;
  feedRack?: FeedRack | null;
  stepIndex: number;
  stepCount: number;
}) {
  const share = state?.liquidSharePercent ?? 0;
  const powered = (state?.powerWatts ?? 0) > 0;
  const feed = state && "psusLive" in state ? (state as FeedState) : null;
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
      {feed && (
        <>
          <div className="stat">
            <span>feeds / supplies live</span>
            <span>
              {feed.feedsUp} of 2 / {feed.psusLive} of 6
            </span>
          </div>
          <div className="stat">
            <span>supplies can deliver</span>
            <span>{feed.supplyCapacityWatts.toLocaleString("en-US")} W</span>
          </div>
          <div className="stat">
            <span>parts ask of them</span>
            <span>{feed.supplyOutputWatts.toLocaleString("en-US")} W</span>
          </div>
          <div className="stat">
            <span>shortfall</span>
            <span>{feed.shortfallWatts.toLocaleString("en-US")} W</span>
          </div>
          <div className="stat">
            <span>each GPU{feed.phase === "capped" ? " (no more than)" : ""}</span>
            <span>{feed.gpuWattsEach.toLocaleString("en-US")} W</span>
          </div>
        </>
      )}
      <div className="stat">
        <span>server power</span>
        <span>{state ? fmtWatts(state.powerWatts) : "0 W"}</span>
      </div>
      <div className="stat">
        <span>heat to liquid</span>
        <span>{state ? `${state.liquidWatts.toLocaleString("en-US")} W` : "0 W"}</span>
      </div>
      <div className="stat">
        <span>heat to air</span>
        <span>{state ? `${state.airWatts.toLocaleString("en-US")} W` : "0 W"}</span>
      </div>
      {/* The ledger as one bar: liquid from the left, air the remainder. */}
      <div
        className="heat-split"
        role="img"
        aria-label={
          powered
            ? `${share}% of heat to liquid, ${Math.round((100 - share) * 10) / 10}% to air`
            : "No heat: the server draws no power"
        }
      >
        <i className="heat-liquid" style={{ width: powered ? `${share}%` : "0%" }} />
        <i className="heat-air" style={{ width: powered ? `${100 - share}%` : "0%" }} />
      </div>
      <div className="stat">
        <span>liquid share</span>
        <span>{powered ? `${share}%` : "—"}</span>
      </div>
      <div className="stat">
        <span>coolant flow / rise</span>
        <span>
          {state ? `${state.coolantLpm} L/min / ${state.coolantRiseC} °C` : "0 L/min"}
        </span>
      </div>
      <div className="stat">
        <span>fan duty</span>
        <span>{state ? `${state.fanPercent}%` : "0%"}</span>
      </div>
      <div className="stat">
        <span>GPUs in NVLink domain</span>
        <span>{state ? `${state.gpusInDomain} / 8` : "0 / 8"}</span>
      </div>
      <div className="stat">
        <span>NICs on the fabric</span>
        <span>{state ? `${state.nicsUp} / 8` : "0 / 8"}</span>
      </div>
      <div className="stat">
        <span>elapsed (typical)</span>
        <span>{state ? `t+${state.elapsedSeconds}s` : "t+0s"}</span>
      </div>
      {feedRack && (
        <>
          <h2 style={{ marginTop: 14 }}>Rack on one feed</h2>
          <div className="stat">
            <span>{feedRack.servers} servers, both feeds</span>
            <span>{fmtKw(feedRack.fullWatts)}</span>
          </div>
          <div className="stat">
            <span>{feedRack.servers} servers, GPUs capped</span>
            <span>{fmtKw(feedRack.cappedWatts)}</span>
          </div>
          <div className="stat">
            <span>of which the supplies deliver</span>
            <span>{fmtKw(feedRack.cappedOutputWatts)}</span>
          </div>
        </>
      )}
      {rack && (
        <>
          <h2 style={{ marginTop: 14 }}>One rack at full load</h2>
          <div className="stat">
            <span>GPUs per rack (Dell)</span>
            <span>{rack.gpusPerRack}</span>
          </div>
          <div className="stat">
            <span>servers / rack units</span>
            <span>
              {rack.serversPerRack} / {rack.rackUnitsOfServers}U
            </span>
          </div>
          <div className="stat">
            <span>rack heat to liquid</span>
            <span>{fmtKw(rack.rackLiquidWatts)}</span>
          </div>
          <div className="stat">
            <span>rack heat to air</span>
            <span>{fmtKw(rack.rackAirWatts)}</span>
          </div>
          <div className="stat">
            <span>same {rack.rackUnitsOfServers}U, air-cooled {rack.airCooledServerRackUnits}U servers</span>
            <span>{rack.airCooledGpusInSameUnits} GPUs</span>
          </div>
        </>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Heat to liquid plus heat to air equals server power on every step.
        Each part's watts go to liquid if the part sits under a cold plate
        and to air if it does not. The 70% capture and the 96 GPUs per rack
        are Dell's figures. The watts for each part, the flow, the fan duty
        and the timings are typical values chosen to show shape and order
        of magnitude, not a measurement of your server. The rack rows
        multiply the full-load step by twelve.
      </div>
    </div>
  );
}
