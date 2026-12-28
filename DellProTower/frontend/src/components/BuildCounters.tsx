import type { BuildPhase, BuildState, FitRow, LedgerPart, OrderEcho, SourceTag, Verdict } from "../types";

const PHASE_LABEL: Record<BuildPhase, string> = {
  pick: "the order, on paper",
  supply: "the supply's verdict",
  refused: "refused, nothing powered",
  post: "firmware and memory check",
  idle: "idle at the desktop",
  office: "office work",
  full: "full load",
};

export const SOURCE_LABEL: Record<SourceTag, string> = {
  dell: "Dell",
  maker: "maker",
  estimate: "estimate",
};

const w = (n: number | null | undefined) => (n == null ? "cannot carry it" : `${n.toLocaleString("en-US")} W`);

export function BuildCounters({
  state,
  stepIndex,
  stepCount,
  order,
  verdict,
}: {
  state: BuildState | null;
  stepIndex: number;
  stepCount: number;
  order: OrderEcho | null;
  verdict: Verdict | null;
}) {
  const rating = state?.psuRatingWatts ?? 180;
  const running = !!state && state.dcWatts > 0;
  // Below 20% load the efficiency, and so the heat, is an estimate.
  const otherRating = rating === 180 ? 360 : 180;
  const otherEstimated = running && state.dcWatts / otherRating < 0.2;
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
        <span>order at full load</span>
        <span>
          {w(state?.plannedDcWatts)} of {rating} W
        </span>
      </div>
      <div className="stat">
        <span>the supply leaves a card</span>
        <span>{w(verdict?.cardAllowanceWatts)}</span>
      </div>
      <div className="stat">
        <span>verdict</span>
        <span>{!verdict ? "—" : verdict.fits ? "accepted" : `refused, ${verdict.shortByWatts} W short`}</span>
      </div>
      <div className="stat">
        <span>processor</span>
        <span>{w(state?.cpuWatts ?? 0)}</span>
      </div>
      <div className="stat">
        <span>graphics card</span>
        <span>{w(state?.cardWatts ?? 0)}</span>
      </div>
      <div className="stat">
        <span>board, ports and fans</span>
        <span>{w(state?.boardWatts ?? 0)}</span>
      </div>
      <div className="stat">
        <span>memory</span>
        <span>{w(state?.memoryWatts ?? 0)}</span>
      </div>
      <div className="stat">
        <span>drive</span>
        <span>{w(state?.driveWatts ?? 0)}</span>
      </div>
      <div className="stat">
        <span>DC load (the sum)</span>
        <span>
          {w(state?.dcWatts ?? 0)} · {state?.loadPercent ?? 0}%
        </span>
      </div>
      <div className="stat">
        <span>headroom under {rating} W</span>
        <span>{w(state?.headroomWatts ?? 0)}</span>
      </div>
      <div className="stat">
        <span>supply efficiency{running && state.loadPercent < 20 ? " (estimate)" : ""}</span>
        <span>{running ? `${state.efficiencyPercent}%` : "—"}</span>
      </div>
      <div className="stat">
        <span>from the wall</span>
        <span>{w(state?.wallWatts ?? 0)}</span>
      </div>
      <div className="stat">
        <span>heat left in the supply</span>
        <span>{w(state?.supplyHeatWatts ?? 0)}</span>
      </div>
      <div className="stat">
        <span>
          heat on the {order?.otherSupplyName ?? "other"} supply
          {otherEstimated ? " (estimate)" : ""}
        </span>
        <span>{running ? w(state.otherSupplyHeatWatts) : "—"}</span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? `t+${state.elapsedSeconds}s` : "t+0s"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Supply ratings are Dell's; the supply grades are estimates. The parts
        table says where the processor's watts come from. Card
        watts are their makers', except the RX 6300's, an estimate. The 35 W for everything else, each step's
        share of it, efficiency below 20% load and the timings are estimates.
        Efficiency above that is the 80 PLUS minimum for the grade at 115 V.
      </div>
    </div>
  );
}

// The order's rows at full load, each with where its figure came from.
export function PartsTable({ parts, verdict }: { parts: LedgerPart[]; verdict: Verdict | null }) {
  if (parts.length === 0 || !verdict) return null;
  return (
    <div className="an-panel order-parts">
      <h2>The order at full load</h2>
      <table className="fit-table">
        <thead>
          <tr>
            <th>Part</th>
            <th>Watts</th>
            <th>Figure from</th>
          </tr>
        </thead>
        <tbody>
          {parts.map((p) => (
            <tr key={p.id} className="fit-row" title={p.note}>
              <td>{p.name}</td>
              <td>{p.watts} W</td>
              <td>{SOURCE_LABEL[p.source]}</td>
            </tr>
          ))}
          <tr className="fit-row fit-fitted">
            <td>Sum, against the {verdict.psuRatingWatts} W supply</td>
            <td>{verdict.plannedDcWatts} W</td>
            <td className={verdict.fits ? "fit-yes" : "fit-no"}>
              {verdict.fits ? "accepted" : `refused, ${verdict.shortByWatts} W short`}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  );
}

// Every card with the chosen processor, on both supplies.
export function FitTable({ rows, order }: { rows: FitRow[]; order: OrderEcho | null }) {
  if (rows.length === 0 || !order) return null;
  const cell = (fits: boolean, wall: number | null, heat: number | null) =>
    fits ? `${wall} W wall, ${heat} W heat` : "refused";
  return (
    <div className="an-panel">
      <h2>Every card on both supplies</h2>
      <p className="mini">
        With the {order.cpuName}, at full load. The rule is the sum against
        the rating; Dell's own rule for which card needs which supply was not
        found.
      </p>
      <table className="fit-table">
        <thead>
          <tr>
            <th>Card</th>
            <th>Card watts</th>
            <th>Order</th>
            <th>180 W Bronze</th>
            <th>360 W Platinum</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.cardId} className={r.ordered ? "fit-row fit-fitted" : "fit-row"} title={`Listing: ${r.listing}`}>
              <td>{r.cardName}</td>
              <td>{r.cardId === "integrated" ? "no card" : `${r.cardWatts} W (${SOURCE_LABEL[r.source]})`}</td>
              <td>{r.plannedDcWatts} W</td>
              <td className={r.fitsSmall ? undefined : "fit-no"}>
                {cell(r.fitsSmall, r.wallSmallWatts, r.heatSmallWatts)}
              </td>
              <td className={r.fitsLarge ? undefined : "fit-no"}>
                {cell(r.fitsLarge, r.wallLargeWatts, r.heatLargeWatts)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="mini" style={{ marginTop: 8 }}>
        The marked row is the card in this order. Dell's US configurator listed
        the Radeon RX 6300, RTX A400 and Radeon RX 7400 on 2026-12-19. The
        GeForce RTX 5060 is named in Dell's brochure as read on 2026-12-13; the
        configurator did not list it, and it is over the slot's 75 W, so it
        also needs a cable from the supply.
      </div>
    </div>
  );
}
