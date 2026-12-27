import { LINE_RANGE, watts } from "../feedBars";
import type { Arithmetic, FeedState } from "../types";

export function FeedCounters({
  state,
  arithmetic,
  stepIndex,
  stepCount,
}: {
  state: FeedState | null;
  arithmetic: Arithmetic | null;
  stepIndex: number;
  stepCount: number;
}) {
  const s = state;
  const a = arithmetic;
  if (!s) return null;
  const runs = s.demandWatts > 0;
  const rows: [string, string][] = [
    ["step", `${stepIndex + 1} / ${stepCount}`],
    ["feed", LINE_RANGE[s.line]],
    ["supplies", `${s.suppliesPresent} × ${s.supplyLabel}`],
    ["one supply gives", watts(s.singleSupplyWatts)],
    ["the build", watts(s.buildWatts)],
    ["of which processors (sourced)", watts(s.sourcedWatts)],
    ["redundant at this voltage", s.redundantAtThisVoltage ? "yes" : "no"],
    [s.headroomWatts >= 0 ? "spare on one supply" : "missing from one supply", watts(Math.abs(s.headroomWatts))],
    ["each supply gives now", runs ? watts(s.perSupplyWatts) : "the build is not running"],
    ["shortfall now", runs ? watts(s.shortfallWatts) : "the build is not running"],
    ["at the wall (estimate)", runs && s.wallWatts > 0 ? `${watts(s.wallWatts)}, ${s.wallAmpsPerFeed.toFixed(1)} A a feed` : "the build is not running"],
    ["processors", a ? `${s.processorsOnline} / ${a.sockets}` : "0"],
    ["memory", `${s.dimmsInstalled} DIMMs, ${s.memoryGb / 1024} TB at ${s.memorySpeedMts} MT/s`],
  ];
  return (
    <div className="an-panel">
      <h2>Counters</h2>
      {rows.map(([k, v]) => (
        <div className="stat" key={k}>
          <span>{k}</span>
          <span>{v}</span>
        </div>
      ))}
      {a && (
        <div className="mini" style={{ marginTop: 8 }}>
          The largest output any R860 supply has at {LINE_RANGE.low} is{" "}
          {watts(a.largestLowLineWatts)}, from the {a.largestLowLineSupply}. Four 350 W processors ask for{" "}
          {watts(a.fullProcessorWatts)} before a single DIMM. Amps use {a.highLineVolts} V and {a.lowLineVolts} V;
          the verdict does not depend on either.
        </div>
      )}
    </div>
  );
}
